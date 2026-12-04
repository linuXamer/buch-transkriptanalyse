"""Praeprozessor: noScribe-Transkript -> fortlaufend nummerierte Saetze (S001+)
mit Interaktionsfeldern und Sequenzierung.

Kontrakt (Version 1.0):
- parse_turns(text) -> list[dict] mit sprecher, zeitmarke, turn_id, inhalt
- split_saetze(text) -> list[str]
- baue_saetze(turns) -> list[Satz]
- sequenziere(saetze, max_saetze, min_saetze, grenzen) -> list[Sequenz]
- sequenz_text(seq) -> "S001 (S00, 00:00:34; Satzabbruch): text"
- baue(transkript, max_saetze, grenzen) -> vollstaendiges JSON-serialisierbares Dict

Regeln: deutsche Satztrennung mit Abkuerzungs- und Pausenschutz; Satzabbruch
und Satzergaenzung als Interaktionsfelder; Chunking am Themenschritt vor der
Satzanzahl (min 12 / default 20 / Obergrenze 25), manuelle Grenzen als
1-basierte End-Indizes.
"""

from __future__ import annotations

import re
from dataclasses import dataclass, field
from typing import Optional

TURN_RE = re.compile(r"^(S\d+)\s*\[(\d{2}:\d{2}:\d{2})\]\s*:\s*(.*)$")
ZEITMARKE_RE = re.compile(r"\[(\d{2}:\d{2}:\d{2})\]")
PAUSE_RE = re.compile(r"\(\.{1,5}\)")
ABKUERZUNGS_RE = re.compile(
    r"(?:\b(?:usw|bzw|ca|nr|abs|dr|prof|jhrg|ggfs|evtl|bspw|etc|inkl|exkl|"
    r"v|u|z|b|a|m|s|ff|ua|dh|d\.h)\.)\s*$",
    re.IGNORECASE,
)
INTERVIEWER = "S02"  # per Population (Modul 1): s02 ist der Interviewer
METAKOMMENTAR_RE = re.compile(
    r"\b(mir (?:ging|war)|ich (?:ging|wollte|dachte|hätte|haette|meine|frage)|"
    r"meine frage|frage gestellt|was ich|hab ich gefragt|habe ich gefragt|"
    r"wie ich das meine|entschuldig)\b",
    re.IGNORECASE,
)

MIN_SAEETZE_DEFAULT = 12
MAX_SAEETZE_DEFAULT = 20
MAX_SAEETZE_CAP = 25


@dataclass
class Satz:
    satz_id: str
    turn_id: int
    sprecher: str
    zeitmarke: str
    text: str
    abbruch: bool = False
    ergaenzungsverdacht: bool = False
    metakommentar: bool = False

    def als_dict(self) -> dict:
        return {
            "satz_id": self.satz_id,
            "turn_id": self.turn_id,
            "sprecher": self.sprecher,
            "zeitmarke": self.zeitmarke,
            "text": self.text,
            "abbruch": self.abbruch,
            "ergaenzungsverdacht": self.ergaenzungsverdacht,
            "metakommentar": self.metakommentar,
        }


@dataclass
class Sequenz:
    seq_id: int
    saetze: list[Satz] = field(default_factory=list)

    @property
    def satz_spanne(self) -> str:
        erste = self.saetze[0].satz_id if self.saetze else "-"
        letzte = self.saetze[-1].satz_id if self.saetze else "-"
        return f"{erste}-{letzte}"

    @property
    def start_zeit(self) -> str:
        return self.saetze[0].zeitmarke if self.saetze else ""

    @property
    def end_zeit(self) -> str:
        return self.saetze[-1].zeitmarke if self.saetze else ""

    def als_dict(self) -> dict:
        return {
            "seq_id": self.seq_id,
            "satz_spanne": self.satz_spanne,
            "start_zeit": self.start_zeit,
            "end_zeit": self.end_zeit,
            "saetze": [s.als_dict() for s in self.saetze],
        }


def parse_turns(text: str) -> list[dict]:
    """Liest noScribe-Turns. Zeilen vor dem ersten Turn (Kopfzeilen) werden
    verworfen; Fortsetzungszeilen ohne Turn-Muster werden an den letzten
    Turn angehaengt."""
    turns: list[dict] = []
    for zeile in text.split("\n"):
        zeile = zeile.rstrip()
        if not zeile.strip():
            continue
        m = TURN_RE.match(zeile)
        if m:
            turns.append(
                {
                    "sprecher": m.group(1),
                    "zeitmarke": m.group(2),
                    "inhalt": m.group(3).strip(),
                    "turn_id": len(turns) + 1,
                }
            )
        elif turns:
            turns[-1]["inhalt"] += " " + zeile.strip()
        # Zeilen vor dem ersten Turn (Kopf) werden ignoriert.
    return turns


def _ist_schlusszeichen(text: str) -> bool:
    """Satz gilt als vollstaendig, wenn er (nach Pausenmarken) auf
    Schlusszeichen endet. Abbrueche wie '... und' oder 'Ja,' gelten nicht."""
    rest = text.rstrip()
    while True:
        m = PAUSE_RE.search(rest)
        endet_mit_pause = m and m.end() == len(rest)
        if endet_mit_pause:
            rest = rest[: m.start()].rstrip()
        else:
            break
    return bool(rest) and rest[-1] in ".!?:\"“»«…"


def split_saetze(text: str) -> list[str]:
    """Trennt deutschen Text in Saetze. Schutzregeln:
    - Abkuerzungen (z. B., u. a., usw., NDR am Segment-Ende erkannt)
    - Kleinbuchstaben-Fortsetzung und einzelne Abkuerzungsbuchstaben
    - Pausenmarken (...) bleiben am vorherigen Satz haften und wirken
      selbst als Grenze."""
    saetze: list[str] = []
    start = 0
    n = len(text)
    i = 0
    while i < n:
        pauze = PAUSE_RE.match(text, i)
        if pauze:
            # Grenze hinter der Pause, wenn Grossbuchstabe folgt.
            rest = text[pauze.end():].lstrip()
            if rest and (rest[0].isupper() or rest[0] in "«„"):
                saetze.append(text[start : pauze.end()].strip())
                start = pauze.end()
                while start < n and text[start] == " ":
                    start += 1
            i = pauze.end()
            continue
        if text[i] in ".!?":
            # Moegliche Grenze hinter dem Schlusszeichen.
            j = i + 1
            # Folgepunkt schliesst (z. B. '...') -> kein Satzschluss.
            if j < n and text[j] in ".!?":
                i = j
                continue
            rest = text[j:].lstrip()
            segment = text[start:j]
            if ABKUERZUNGS_RE.search(segment.rstrip()):
                i = j
                continue
            if rest:
                if rest[0].islower() or rest[0] in "([:;,.-":
                    i = j
                    continue
                if re.match(r"^[A-Za-zÄÖÜäöü]\.\s", rest):
                    i = j
                    continue
                saetze.append(text[start:j].strip())
                start = j
            i = j
            continue
        i += 1
    schluss = text[start:].strip()
    if schluss:
        saetze.append(schluss)
    return saetze


def baue_saetze(turns: list[dict], satz_offset: int = 0) -> list[Satz]:
    """Fortlaufende Nummerierung S001+, Interaktionsfelder je Satz.
    satz_offset erlaubt blockweise Laeufe: Saetze werden global
    weiternummeriert (z. B. Offset 240 -> S241ff. bei 3-stelliger
    Formatierung aufgefuellt)."""
    saetze: list[Satz] = []
    for turn in turns:
        rohteile = split_saetze(turn["inhalt"])
        erster = True
        for rohteil in rohteile:
            satz = Satz(
                satz_id=f"S{len(saetze) + 1 + satz_offset:03d}",
                turn_id=turn["turn_id"],
                sprecher=turn["sprecher"],
                zeitmarke=turn["zeitmarke"],
                text=rohteil,
                abbruch=not _ist_schlusszeichen(rohteil),
                ergaenzungsverdacht=erster
                and bool(rohteil)
                and rohteil[0].islower(),
                metakommentar=turn["sprecher"] == INTERVIEWER
                and bool(METAKOMMENTAR_RE.search(rohteil)),
            )
            saetze.append(satz)
            erster = False
    return saetze


def _ist_turngrenze(saetze: list[Satz], i: int) -> bool:
    """saetze[i] beginnt einen neuen Turn."""
    return 0 < i < len(saetze) and saetze[i].turn_id != saetze[i - 1].turn_id


def sequenziere(
    saetze: list[Satz],
    max_saetze: int = MAX_SAEETZE_DEFAULT,
    min_saetze: int = MIN_SAEETZE_DEFAULT,
    grenzen: Optional[list[int]] = None,
    seq_offset: int = 0,
) -> list[Sequenz]:
    """Chunking am Themenschritt vor der Satzanzahl: Grenze an der ersten
    Turngrenze ab min_saetze, haechstens max_saetze (Cap 25). Manuelle
    Grenzen: 1-basierte End-Indizes der Saetze (Themenschritte).
    seq_offset nummeriert die Sequenzen global weiter (Bloecke)."""
    max_saetze = max(1, min(max_saetze, MAX_SAEETZE_CAP))
    min_saetze = max(1, min(min_saetze, max_saetze))
    sequenzen: list[Sequenz] = []
    n = len(saetze)
    if n == 0:
        return sequenzen

    if grenzen:
        grenzen = sorted({int(g) for g in grenzen if 1 <= int(g) <= n})
        start = 0
        seq_id = 1 + seq_offset
        for g in grenzen:
            if saetze[start:g]:
                sequenzen.append(Sequenz(seq_id=seq_id, saetze=saetze[start:g]))
                seq_id += 1
            start = g
        if saetze[start:]:
            sequenzen.append(Sequenz(seq_id=seq_id, saetze=saetze[start:]))
        return sequenzen

    start = 0
    seq_id = 1 + seq_offset
    while start < n:
        rest = n - start
        if rest <= max_saetze:
            ende = n
        else:
            ende = start + max_saetze
            # Erste Turngrenze ab min_saetze suchen (Grenze am Themenschritt).
            i = start + min_saetze
            while i < ende and not _ist_turngrenze(saetze, i):
                i += 1
            if i < ende:
                ende = i
            # sonst: harte Grenze bei max_saetze (Turn laenger als Fenster)
        sequenzen.append(Sequenz(seq_id=seq_id, saetze=saetze[start:ende]))
        seq_id += 1
        start = ende
    return sequenzen


def sequenz_text(seq: Sequenz) -> str:
    """Rendert den Sequenztext fuer die LLM-Paesse:
    'S001 (S00, 00:00:34; Satzabbruch): text'."""
    zeilen = []
    for s in seq.saetze:
        merkmale = ""
        if s.abbruch:
            merkmale += "; Satzabbruch"
        if s.ergaenzungsverdacht:
            merkmale += "; Satzergaenzung"
        if s.metakommentar:
            merkmale += "; Interviewer-Metakommentar"
        zeilen.append(f"{s.satz_id} ({s.sprecher}, {s.zeitmarke}{merkmale}): {s.text}")
    return "\n".join(zeilen)


def baue(
    transkript: str,
    max_saetze: int = MAX_SAEETZE_DEFAULT,
    grenzen: Optional[list[int]] = None,
    satz_offset: int = 0,
    seq_offset: int = 0,
) -> dict:
    """Vollstaendige Praeprozessor-Ausgabe, JSON-serialisierbar.
    satz_offset/seq_offset ermoeglichen blockweise Laeufe ueber das
    2-MB-Payload-Limit hinweg mit globaler Nummerierung."""
    turns = parse_turns(transkript)
    saetze = baue_saetze(turns, satz_offset=satz_offset)
    sequenzen = sequenziere(
        saetze,
        max_saetze=min(max_saetze, MAX_SAEETZE_CAP),
        grenzen=grenzen,
        seq_offset=seq_offset,
    )
    return {
        "anzahl_turns": len(turns),
        "anzahl_saetze": len(saetze),
        "anzahl_sequenzen": len(sequenzen),
        "anzahl_abbrueche": sum(1 for s in saetze if s.abbruch),
        "anzahl_ergaenzungen": sum(1 for s in saetze if s.ergaenzungsverdacht),
        "anzahl_metakommentare": sum(1 for s in saetze if s.metakommentar),
        "saetze": [s.als_dict() for s in saetze],
        "sequenzen": [
            {**q.als_dict(), "text": sequenz_text(q)} for q in sequenzen
        ],
    }
