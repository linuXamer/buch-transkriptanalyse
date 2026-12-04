"""Workflow: Kruse-Feinanalyse (Version 1.0, Prompt eingefroren).

Ablauf je Sequenz: Praeprozessor -> Pass A (je Satz, temperaturarm) ->
Pass B (Interpretation/Abduktion) -> deterministische Pruefung (Code) ->
Pass C (Kritik-Zweitinstanz) -> ggf. Ueberarbeitungsrunden (max_runden) ->
Markdown-Rendering. Optional parallel zu Pass B: Zweitmeinung mit anderem
Modell auf derselben Pass-A-Basis (gleicher eingefrorener Pass-B-Prompt)
plus deterministischem Abgleich. Am Ende optional Fallmemo (Fallhoehe).

Volllaeufe ueber viele Sequenzen: Das 2-MB-Payload-Limit (Temporal,
siehe Mistral-Doku) verbietet Riesen-Ergebnisse. Deshalb koennen Bloecke
mit satz_offset/seq_offset global nummeriert in getrennten Ausfuehrungen
analysiert werden (ergebnis_details=false), das Fallmemo folgt dann in
einem eigenen Lauf (nur_fallmemo + fallmemo_kerns).
"""

from __future__ import annotations

import asyncio
import json
import logging
import re
from datetime import timedelta
from typing import Any, Optional

import mistralai.workflows as workflows
from mistralai.workflows import Depends
from mistralai.workflows.client import get_mistral_client
from pydantic import BaseModel

from worker import deterministic, preprocess, prompts, render, text_utils

logger = logging.getLogger("kruse-feinanalyse")

TEMP_PASS_A = 0.1
TEMP_PASS_B = 0.5
TEMP_PASS_C = 0.2
TEMP_FALLMEMO = 0.4
TEMP_PASS_R = 0.1

# Transiente API-Fehler (Rate-Limit, Ueberlastung, kurzzeitige 5xx/520 der
# Chat-Completions-Endpunkte) werden mit exponentiellem Backoff wiederholt.
# Logikfehler im Worker-Code matchen dieses Muster nicht und schlagen
# weiterhin sofort fehl.
_TRANSIENT_RE = re.compile(
    r"\b(429|5[0-9][0-9])\b|timeout|timed?\s*out|connection|overloaded|unavailable",
    re.IGNORECASE,
)


async def _complete_mit_retry(
    client: Any,
    anfrage: dict[str, Any],
    versuche: int = 4,
    erster_wart: float = 10.0,
) -> Any:
    """Chat-Completion mit Retry auf transiente API-Fehler."""
    for versuch in range(1, versuche + 1):
        try:
            return await client.chat.complete_async(**anfrage)
        except Exception as e:  # noqa: BLE001
            if versuch == versuche or not _TRANSIENT_RE.search(str(e)):
                raise
            wart = erster_wart * (2 ** (versuch - 1))
            logger.warning(
                "Transienter API-Fehler (Versuch %s/%s, warte %.0fs): %s",
                versuch, versuche, wart, str(e)[:300],
            )
            await asyncio.sleep(wart)


class KruseInput(BaseModel):
    int_id: str
    transkript: str
    model_pass_a: str = "mistral-small-latest"
    model_pass_b: str = "mistral-large-latest"
    model_pass_c: str = "mistral-small-latest"
    max_saetze_pro_sequenz: int = 20
    sequenzgrenzen: Optional[list[int]] = None
    fallmemo: bool = True
    dry_run: bool = False
    max_runden: int = 2
    zweitmeinung: bool = False
    model_zweit: str = "zai-glm-5-3"
    ergebnis_details: bool = True
    satz_offset: int = 0
    seq_offset: int = 0
    nur_fallmemo: bool = False
    fallmemo_kerns: Optional[str] = None
    nur_redaktion: bool = False
    redaktion_sequenzen: Optional[str] = None


def _ist_ueberarbeiten(pass_c: dict[str, Any]) -> bool:
    urteil = str(pass_c.get("gesamturteil", "")).upper()
    return "UEBERARBEITEN" in urteil and "BESTANDEN" not in urteil


@workflows.activity(
    start_to_close_timeout=timedelta(minutes=10),
    retry_policy_max_attempts=3,
    retry_policy_backoff_coefficient=2.0,
)
async def pass_a_activity(
    int_id: str,
    seq: dict[str, Any],
    model: str,
    client=Depends(get_mistral_client),
) -> dict[str, Any]:
    """Pass A: Deskription je Satz. Gibt {"saetze": [...]} zurueck."""
    system = text_utils.fuelle(
        prompts.SYSTEM_BASIS,
        int_id=int_id,
        seq_id=str(seq["seq_id"]),
        satz_spanne=seq["satz_spanne"],
    )
    nutzer = text_utils.fuelle(prompts.PASS_A_PROMPT, sequenz=seq["text"])
    antwort = await _complete_mit_retry(
        client,
        {
            "model": model,
            "messages": [
                {"role": "system", "content": system},
                {"role": "user", "content": nutzer},
            ],
            "temperature": TEMP_PASS_A,
            "response_format": {"type": "json_object"},
        },
    )
    ergebnis = text_utils.extract_json(antwort.choices[0].message.content)
    if "saetze" not in ergebnis:
        ergebnis = {"saetze": [ergebnis] if isinstance(ergebnis, dict) else ergebnis}
    return ergebnis


@workflows.activity(
    start_to_close_timeout=timedelta(minutes=10),
    retry_policy_max_attempts=3,
    retry_policy_backoff_coefficient=2.0,
)
async def pass_b_activity(
    int_id: str,
    seq: dict[str, Any],
    pass_a_json: dict[str, Any],
    model: str,
    pass_c_json: Optional[dict[str, Any]] = None,
    response_format_json: bool = True,
    client=Depends(get_mistral_client),
) -> dict[str, Any]:
    """Pass B: Interpretation/Abduktion. Bei Ueberarbeitungsrunden wird
    die Pass-C-Kritik mitgegeben, damit gezielt korrigiert wird. Der
    JSON-Mode ist abschaltbar: nicht jedes Modell der Plattform (z. B.
    die Zweitmeinung) unterstuetzt response_format; ohne ihn faengt
    text_utils.extract_json() das JSON aus der Freitextantwort."""
    system = text_utils.fuelle(
        prompts.SYSTEM_BASIS,
        int_id=int_id,
        seq_id=str(seq["seq_id"]),
        satz_spanne=seq["satz_spanne"],
    )
    nutzer = text_utils.fuelle(
        prompts.PASS_B_PROMPT,
        sequenz=seq["text"],
        pass_a_json=json.dumps(pass_a_json, ensure_ascii=False),
    )
    if pass_c_json:
        nutzer += "\n\nPASS-C-KRITIK (zu beruecksichtigen)\n" + json.dumps(
            pass_c_json, ensure_ascii=False
        )
    anfrage: dict[str, Any] = {
        "model": model,
        "messages": [
            {"role": "system", "content": system},
            {"role": "user", "content": nutzer},
        ],
        "temperature": TEMP_PASS_B,
    }
    if response_format_json:
        anfrage["response_format"] = {"type": "json_object"}
    antwort = await _complete_mit_retry(client, anfrage)
    return text_utils.extract_json(antwort.choices[0].message.content)


@workflows.activity(
    start_to_close_timeout=timedelta(minutes=10),
    retry_policy_max_attempts=3,
    retry_policy_backoff_coefficient=2.0,
)
async def pass_c_activity(
    int_id: str,
    seq: dict[str, Any],
    det_json: dict[str, Any],
    pass_a_json: dict[str, Any],
    pass_b_json: dict[str, Any],
    model: str,
    client=Depends(get_mistral_client),
) -> dict[str, Any]:
    """Pass C: Kritik-Zweitinstanz."""
    system = text_utils.fuelle(
        prompts.SYSTEM_BASIS,
        int_id=int_id,
        seq_id=str(seq["seq_id"]),
        satz_spanne=seq["satz_spanne"],
    )
    nutzer = text_utils.fuelle(
        prompts.PASS_C_PROMPT,
        sequenz=seq["text"],
        det_json=json.dumps(det_json, ensure_ascii=False),
        pass_a_json=json.dumps(pass_a_json, ensure_ascii=False),
        pass_b_json=json.dumps(pass_b_json, ensure_ascii=False),
    )
    antwort = await _complete_mit_retry(
        client,
        {
            "model": model,
            "messages": [
                {"role": "system", "content": system},
                {"role": "user", "content": nutzer},
            ],
            "temperature": TEMP_PASS_C,
            "response_format": {"type": "json_object"},
        },
    )
    return text_utils.extract_json(antwort.choices[0].message.content)


@workflows.activity(
    start_to_close_timeout=timedelta(minutes=10),
    retry_policy_max_attempts=3,
    retry_policy_backoff_coefficient=2.0,
)
async def fallmemo_activity(
    int_id: str,
    sequenzergebnisse_json: str,
    model: str,
    client=Depends(get_mistral_client),
) -> str:
    """Fallmemo auf Fallhoehe."""
    nutzer = text_utils.fuelle(
        prompts.FALLMEMO_PROMPT,
        int_id=int_id,
        sequenzergebnisse_json=sequenzergebnisse_json,
    )
    antwort = await _complete_mit_retry(
        client,
        {
            "model": model,
            "messages": [{"role": "user", "content": nutzer}],
            "temperature": TEMP_FALLMEMO,
        },
    )
    return text_utils.nachricht_inhalt(antwort.choices[0].message.content)


@workflows.activity(
    start_to_close_timeout=timedelta(minutes=10),
    retry_policy_max_attempts=3,
    retry_policy_backoff_coefficient=2.0,
)
async def pass_r_activity(
    int_id: str,
    seq: dict[str, Any],
    sektion_md: str,
    model: str,
    det_json: Optional[dict[str, Any]] = None,
    client=Depends(get_mistral_client),
) -> dict[str, Any]:
    """Pass R (Version R0.2): rein formale Redaktion der Pass-A-
    Deskriptionstabelle einer abgeschlossenen Sequenzanalyse. Die
    eingefrorenen Prompts Version 1.0 (Pass A/B/C) werden nicht
    angefasst; Pass R ist ein nachgeordneter Redaktionsschritt mit
    eigenem Prompt (prompts.REDAKTION_PROMPT). In Korrekturrunden wird
    det_json (noch offene Befunde) mitgegeben, damit gezielt korrigiert
    wird; sektion_md enthaelt dann bereits die redigierte Tabelle."""
    system = text_utils.fuelle(
        prompts.SYSTEM_BASIS,
        int_id=int_id,
        seq_id=str(seq["seq_id"]),
        satz_spanne=seq["satz_spanne"],
    )
    nutzer = text_utils.fuelle(
        prompts.REDAKTION_PROMPT,
        sequenz=seq["text"],
        sektion_md=sektion_md,
    )
    if det_json:
        nutzer += "\n" + text_utils.fuelle(
            prompts.REDAKTION_KORREKTUR_PROMPT,
            det_json=json.dumps(det_json, ensure_ascii=False),
        )
    antwort = await _complete_mit_retry(
        client,
        {
            "model": model,
            "messages": [
                {"role": "system", "content": system},
                {"role": "user", "content": nutzer},
            ],
            "temperature": TEMP_PASS_R,
            "response_format": {"type": "json_object"},
        },
    )
    return text_utils.extract_json(antwort.choices[0].message.content)


@workflows.workflow.define(name="kruse-feinanalyse")
class KruseFeinanalyseWorkflow:
    @workflows.workflow.entrypoint
    async def run(self, input: KruseInput) -> dict[str, Any]:
        # 0. Fallmemo-Modus: nur das Fallmemo aus vorgefertigten Kern-
        # ergebnissen (blockweise Volllaeufe: Sequenz-Analysen liefen in
        # separaten Ausfuehrungen mit satz_offset/seq_offset).
        if input.nur_fallmemo:
            if not input.fallmemo_kerns:
                raise ValueError("nur_fallmemo benoetigt fallmemo_kerns (JSON-String)")
            kerns = json.loads(input.fallmemo_kerns)
            memo_text = await fallmemo_activity(
                int_id=input.int_id,
                sequenzergebnisse_json=json.dumps(kerns, ensure_ascii=False),
                model=input.model_pass_b,
            )
            return {
                "int_id": input.int_id,
                "anzahl_sequenzen": len(kerns),
                "gesamturteile": [],
                "markdown": render.render_fallmemo(input.int_id, memo_text),
                "sequenzen_json": [],
            }

        # 1. Deterministische Vorarbeit: Praeprozessor + Sequenzierung.
        if not (5 <= input.max_saetze_pro_sequenz <= 25):
            raise ValueError("max_saetze_pro_sequenz muss zwischen 5 und 25 liegen")
        if not (0 <= input.max_runden <= 4):
            raise ValueError("max_runden muss zwischen 0 und 4 liegen")
        if input.satz_offset < 0 or input.seq_offset < 0:
            raise ValueError("satz_offset und seq_offset muessen >= 0 sein")

        # 0b. Redaktionsmodus (Pass R, Version R0.2): rein formale
        # Nachredaktion der Pass-A-Deskriptionstabelle bereits abgeschlossener
        # Sequenzanalysen. Kein neuer Analyselauf: Pass A/B/C werden nicht
        # aufgerufen; die redigierte Tabelle wird deterministisch geprueft
        # (FLOSKEL/ZITAT/KONTAMINATION auf null, Struktur gewahrt) und die
        # interpretationstragenden Abschnitte bleiben unveraendert.
        if input.nur_redaktion:
            if not input.redaktion_sequenzen:
                raise ValueError(
                    "nur_redaktion benoetigt redaktion_sequenzen "
                    "(JSON-String: [{seq_id, sektion_md}])"
                )
            eintraege = json.loads(input.redaktion_sequenzen)
            daten = preprocess.baue(
                input.transkript,
                max_saetze=input.max_saetze_pro_sequenz,
                grenzen=input.sequenzgrenzen,
                satz_offset=input.satz_offset,
                seq_offset=input.seq_offset,
            )
            seq_map = {q["seq_id"]: q for q in daten["sequenzen"]}

            async def redigiere(eintrag: dict[str, Any]) -> dict[str, Any]:
                seq_id = int(eintrag["seq_id"])
                sektion_md = str(eintrag["sektion_md"])
                if seq_id not in seq_map:
                    raise ValueError(
                        f"Sequenz {seq_id} nicht im Transkript-Ausschnitt"
                    )
                seq = seq_map[seq_id]
                teile = render.zerlege_sektion(sektion_md)
                det_vorher = deterministic.lese_det_anzahl(sektion_md)

                # Redaktion mit bis zu max_runden Korrekturrunden: solange
                # die deterministische Pruefung Befunde liefert, wird die
                # redigierte Tabelle als neue Vorlage erneut redigiert,
                # jeweils mit den offenen Befunden als gezieltem Auftrag.
                sektion_vorlage = sektion_md
                pruefung: Optional[dict[str, Any]] = None
                pass_a_neu: dict[str, Any] = {"saetze": []}
                aenderungen: list[dict[str, Any]] = []
                versuch = 0
                while True:
                    versuch += 1
                    ergebnis = await pass_r_activity(
                        int_id=input.int_id,
                        seq=seq,
                        sektion_md=sektion_vorlage,
                        model=input.model_pass_b,
                        det_json=(
                            {"befunde": pruefung["det"]["befunde"]}
                            if pruefung is not None and not pruefung["det"]["ok"]
                            else None
                        ),
                    )
                    aenderungen = ergebnis.get("aenderungen", []) or []
                    pass_a_neu = {"saetze": ergebnis.get("saetze", [])}
                    pruefung = deterministic.pruefe_redaktion(
                        pass_a_neu, seq["text"], teile["satz_ids"]
                    )
                    if pruefung["ok"] or versuch > input.max_runden:
                        break
                    logger.info(
                        "Sequenz %s: Redaktions-Korrekturrunde %d (%d offene Befunde)",
                        seq["satz_spanne"],
                        versuch,
                        pruefung["det"]["anzahl"],
                    )
                    sektion_vorlage = "\n".join(
                        [
                            teile["vor"],
                            render.render_feinanalyse_tabelle(pass_a_neu),
                            teile["nach"],
                        ]
                    )
                anhang = render.render_redaktion_anhang(
                    aenderungen,
                    pruefung,
                    det_vorher,
                )
                sektion_neu = render.redigiere_sektion(
                    sektion_md, pass_a_neu, anhang
                )
                return {
                    "seq_id": seq_id,
                    "satz_spanne": seq["satz_spanne"],
                    "det_vorher": det_vorher,
                    "det_nachher": pruefung["det"]["anzahl"],
                    "struktur_ok": pruefung["struktur_ok"],
                    "ok": pruefung["ok"],
                    "runden": versuch - 1,
                    "aenderungen": aenderungen,
                    "det_befunde_final": pruefung["det"]["befunde"],
                    "sektion_md": sektion_neu,
                }

            redigierte = list(
                await asyncio.gather(*(redigiere(e) for e in eintraege))
            )
            markdown = render.render_redaktion_dokument(
                input.int_id, [e["sektion_md"] for e in redigierte]
            )
            zusammenfassung = [
                {
                    k: e[k]
                    for k in (
                        "seq_id",
                        "satz_spanne",
                        "det_vorher",
                        "det_nachher",
                        "struktur_ok",
                        "ok",
                        "runden",
                        "aenderungen",
                        "det_befunde_final",
                    )
                }
                for e in redigierte
            ]
            return {
                "int_id": input.int_id,
                "anzahl_sequenzen": len(redigierte),
                "gesamturteile": [],
                "markdown": markdown,
                "sequenzen_json": [],
                "redaktion_json": zusammenfassung,
            }

        daten = preprocess.baue(
            input.transkript,
            max_saetze=input.max_saetze_pro_sequenz,
            grenzen=input.sequenzgrenzen,
            satz_offset=input.satz_offset,
            seq_offset=input.seq_offset,
        )
        sequenzen = daten["sequenzen"]
        logger.info(
            "%s: %d Saetze in %d Sequenzen",
            input.int_id,
            daten["anzahl_saetze"],
            len(sequenzen),
        )

        async def analysiere_sequenz(seq: dict[str, Any]) -> dict[str, Any]:
            ergebnis: dict[str, Any] = {
                "seq_id": seq["seq_id"],
                "satz_spanne": seq["satz_spanne"],
                "start_zeit": seq["start_zeit"],
                "end_zeit": seq["end_zeit"],
            }
            if input.dry_run:
                ergebnis["pass_a"] = {"saetze": []}
                ergebnis["pass_b"] = {}
                ergebnis["det"] = {"ok": True, "anzahl": 0, "befunde": []}
                ergebnis["pass_c"] = {"befunde": [], "gesamturteil": "BESTANDEN (dry_run)"}
                return ergebnis

            # Pass A
            pass_a = await pass_a_activity(
                int_id=input.int_id, seq=seq, model=input.model_pass_a
            )
            ergebnis["pass_a"] = pass_a

            # Deterministische Pruefung (Code, nie LLM).
            det = deterministic.pruefe(pass_a, seq["text"])
            ergebnis["det"] = det

            # Pass B (bei Floskel-Befunden wird die Kritik im Prompt sichtbar).
            # Optional parallel: Zweitmeinung, dieselbe Pass-A-Basis, derselbe
            # eingefrorene Pass-B-Prompt, anderes Modell, ohne JSON-Mode und
            # ohne Ueberarbeitungsrunden (unabhaengige zweite Lesung).
            korrektur = {"befunde": det["befunde"]} if not det["ok"] else None
            if input.zweitmeinung:
                pass_b, pass_b_zweit = await asyncio.gather(
                    pass_b_activity(
                        int_id=input.int_id,
                        seq=seq,
                        pass_a_json=pass_a,
                        model=input.model_pass_b,
                        pass_c_json=korrektur,
                    ),
                    pass_b_activity(
                        int_id=input.int_id,
                        seq=seq,
                        pass_a_json=pass_a,
                        model=input.model_zweit,
                        pass_c_json=korrektur,
                        response_format_json=False,
                    ),
                )
            else:
                pass_b = await pass_b_activity(
                    int_id=input.int_id,
                    seq=seq,
                    pass_a_json=pass_a,
                    model=input.model_pass_b,
                    pass_c_json=korrektur,
                )
                pass_b_zweit = None
            ergebnis["pass_b"] = pass_b

            # Pass C + Ueberarbeitungsrunden.
            pass_c = await pass_c_activity(
                int_id=input.int_id,
                seq=seq,
                det_json=det,
                pass_a_json=pass_a,
                pass_b_json=pass_b,
                model=input.model_pass_c,
            )
            runde = 0
            while _ist_ueberarbeiten(pass_c) and runde < input.max_runden:
                runde += 1
                logger.info(
                    "Sequenz %s: Ueberarbeitungsrunde %d", seq["satz_spanne"], runde
                )
                pass_b = await pass_b_activity(
                    int_id=input.int_id,
                    seq=seq,
                    pass_a_json=pass_a,
                    model=input.model_pass_b,
                    pass_c_json=pass_c,
                )
                pass_c = await pass_c_activity(
                    int_id=input.int_id,
                    seq=seq,
                    det_json=det,
                    pass_a_json=pass_a,
                    pass_b_json=pass_b,
                    model=input.model_pass_c,
                )
            ergebnis["pass_b"] = pass_b
            ergebnis["pass_c"] = pass_c
            ergebnis["runden"] = runde
            if pass_b_zweit is not None:
                ergebnis["pass_b_zweit"] = pass_b_zweit
                ergebnis["abgleich"] = deterministic.abgleich(pass_b, pass_b_zweit)
            return ergebnis

        # Sequenzen parallel analysieren (Doku erlaubt asyncio.gather ueber Activities).
        ergebnisse = list(
            await asyncio.gather(*(analysiere_sequenz(q) for q in sequenzen))
        )

        # 2. Markdown-Rendering (deterministisch).
        sequenzen_md = []
        gesamturteile = []
        for erg in ergebnisse:
            sequenzen_md.append(
                render.render_sequenz(
                    seq_id=erg["seq_id"],
                    pass_a=erg["pass_a"],
                    pass_b=erg["pass_b"],
                    pass_c=erg.get("pass_c"),
                    det=erg.get("det"),
                    satz_spanne=erg["satz_spanne"],
                    zeit_spanne=f"{erg['start_zeit']}-{erg['end_zeit']}",
                    pass_b_zweit=erg.get("pass_b_zweit"),
                    zweit_modell=input.model_zweit if input.zweitmeinung else "",
                    abgleich=erg.get("abgleich"),
                )
            )
            gesamturteile.append(
                f"Seq {erg['seq_id']} ({erg['satz_spanne']}): "
                f"{erg.get('pass_c', {}).get('gesamturteil', 'unbekannt')}"
            )

        fallmemo_md = None
        if input.fallmemo and not input.dry_run and ergebnisse:
            kern = [
                {
                    "seq_id": e["seq_id"],
                    "sinnstruktur": e.get("pass_b", {}).get("sinnstruktur", {}),
                    "codes": e.get("pass_b", {}).get("codes", []),
                    "praefertierte_lesart": e.get("pass_b", {})
                    .get("plausibilitaetspruefung", {})
                    .get("praefertierte_lesart", ""),
                }
                for e in ergebnisse
            ]
            memo_text = await fallmemo_activity(
                int_id=input.int_id,
                sequenzergebnisse_json=json.dumps(kern, ensure_ascii=False),
                model=input.model_pass_b,
            )
            fallmemo_md = render.render_fallmemo(input.int_id, memo_text)

        markdown = render.render_dokument(input.int_id, sequenzen_md, fallmemo_md)
        if input.ergebnis_details:
            sequenzen_json: Any = ergebnisse
        else:
            # Kompaktmodus fuer blockweise Volllaeufe: volle Pass-JSONs
            # wuerden das 2-MB-Payload-Limit sprengen; die Analyse selbst
            # steht vollstaendig im Markdown. Kernfelder (Sinnstruktur,
            # Codes, praefertierte Lesart) genuegen fuer das Fallmemo.
            sequenzen_json = [
                {
                    "seq_id": e["seq_id"],
                    "satz_spanne": e["satz_spanne"],
                    "gesamturteil": e.get("pass_c", {}).get("gesamturteil", ""),
                    "runden": e.get("runden", 0),
                    "praefertierte_lesart": e.get("pass_b", {})
                    .get("plausibilitaetspruefung", {})
                    .get("praefertierte_lesart", ""),
                    "sinnstruktur": e.get("pass_b", {}).get("sinnstruktur", {}),
                    "codes": e.get("pass_b", {}).get("codes", []),
                    "abgleich": e.get("abgleich"),
                }
                for e in ergebnisse
            ]
        return {
            "int_id": input.int_id,
            "anzahl_sequenzen": len(ergebnisse),
            "gesamturteile": gesamturteile,
            "markdown": markdown,
            "sequenzen_json": sequenzen_json,
        }
