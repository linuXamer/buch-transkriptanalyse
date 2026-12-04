# buch-transkriptanalyse

Agentische KI-Pipeline zur satzweisen, sequenziellen Feinanalyse von
Interviewtranskripten nach Jan Kruses integrativem Basisverfahren
(Kruse 2015, Analyseheuristiken 491-508). Laeuft als Mistral-Workflow
(Managed Deployment), drei getrennte Pässe pro Sequenz plus deterministische
Fundstellenpruefung.

Prompt-Version: **1.0 (eingefroren, 04. Dezember 2026)**. Die Prompts in
`apps/worker/src/worker/prompts.py` sind identisch mit der Registry
(`kruse-system-basis`, `kruse-pass-a-deskription`, `kruse-pass-b-interpretation`,
`kruse-pass-c-kritik`, je Version 1) und werden nicht mehr geaendert;
Aenderungen nur mit neuer Versionsnummer und Dokumentation.

## Architektur

```
Transkript (noScribe, korrigierte Arbeitsfassung)
  -> preprocess.py    Turn-Parsing, Satztrennung (S001...), Interaktionsfelder
                      (Satzabbruch, Satzergaenzung), Sequenzierung (12-20,
                      Obergrenze 25, am Themenschritt orientiert)
  -> Pass A (LLM)     Deskription je Satz, temperaturarm, JSON-Mode
  -> deterministic.py Floskel-Blacklist + Zitat-Treue (Code, nie LLM)
  -> Pass B (LLM)     Interpretation/Abduktion, 2+ Alternativ-Lesarten
  -> Zweitmeinung     (optional, parallel zu Pass B) unabhaengige zweite
                      Lesung mit anderem Modell auf derselben Pass-A-Basis
                      plus deterministischem Abgleich (Lesart/Codes)
  -> Pass C (LLM)     Kritik-Zweitinstanz; bei UEBERARBEITEN bis max_runden
                      Pass-B-Ueberarbeitung mit Kritik
  -> render.py        Markdown nach eingefrorener Vorlage
  -> Fallmemo (LLM)   sequenzuebergreifendes Memo, prueft Lesart-Kontinuitaet
```

- **Pass A/C:** Default `mistral-small-latest`; **Pass B/Fallmemo:** Default
  `mistral-large-latest`. Alle vier Modelle sind pro Ausfuehrung konfigurierbar.
- Deterministische Pruefung schluckt Floskel- und Zitatfehler nicht: sie
  werden Pass C und ggf. der Pass-B-Ueberarbeitung als Befundliste mitgegeben.
- ASR-Artefakte werden als `[ASR?]` markiert und nicht gedeutet. Vor jedem
  Produktivlauf: korrigierte Arbeitsfassung (Gegenhoeren am Audio), siehe
  Prozess im Projekt.

## Struktur

```
apps/worker/pyproject.toml                  Paket (mistralai-workflows>=3.10)
apps/worker/src/worker/prompts.py           eingefrorene Prompts (Version 1.0)
apps/worker/src/worker/preprocess.py        Praeprozessor (stdlib)
apps/worker/src/worker/deterministic.py     Floskel-/Zitatpruefung (stdlib)
apps/worker/src/worker/text_utils.py        JSON-Extraktion, Platzhalter (stdlib)
apps/worker/src/worker/render.py            Markdown-Rendering (stdlib)
apps/worker/src/worker/workflows/kruse_feinanalyse.py   Workflow-Definition
apps/worker/src/worker/entrypoints/worker.py           Worker-Entrypoint
deploy/docker/Dockerfile.worker             Worker-Image (Managed Deployment)
tests/                                      unittest, nur stdlib
```

Keine `mistral.json`: das Deployment-Tool nimmt Quell- und Dockerfile-Pfade
explizit entgegen (siehe unten).

## Workflow-Input (kruse-feinanalyse)

| Feld | Typ | Default | Bedeutung |
| --- | --- | --- | --- |
| `int_id` | str | Pflicht | Interview-ID (z. B. `kenth-pilot`) |
| `transkript` | str | Pflicht | Transkript im noScribe-Format; die 4 Kopfzeilen vorher entfernen |
| `model_pass_a/b/c` | str | small/small/large | Modelle je Pass |
| `max_saetze_pro_sequenz` | int | 20 | 5-25; Grenze am Themenschritt, vor Satzanzahl |
| `sequenzgrenzen` | list[int] | automatisch | 1-basierte Satz-Endindizes manueller Grenzen |
| `fallmemo` | bool | true | sequenzuebergreifendes Fallmemo am Ende |
| `dry_run` | bool | false | Praeprozessor + Rendering ohne LLM-Aufrufe |
| `max_runden` | int | 2 | 0-4 Pass-B-Ueberarbeitungsrunden bei UEBERARBEITEN |
| `zweitmeinung` | bool | false | zweite unabhaengige Lesung je Sequenz (parallel zu Pass B) |
| `model_zweit` | str | `zai-glm-5-3` | Modell der Zweitmeinung (GLM 5.3; beliebige Plattform-Modell-ID) |
| `ergebnis_details` | bool | true | false: kompakte `sequenzen_json` (Kernfelder statt voller Pass-JSONs) |
| `satz_offset` | int | 0 | globale Weiterzaehlung der Satz-IDs bei blockweisen Laeufen |
| `seq_offset` | int | 0 | globale Weiterzaehlung der Sequenz-Nummern bei blockweisen Laeufen |
| `nur_fallmemo` | bool | false | nur Fallmemo aus `fallmemo_kerns`, ohne Sequenz-Analyse |
| `fallmemo_kerns` | str | - | JSON-String der Sequenz-Kernergebnisse fuer `nur_fallmemo` |

Ausgabe: `gesamturteile` je Sequenz, `markdown` (Gesamtdokument nach Vorlage)
und `sequenzen_json` (alle Pass-Ergebnisse fuer die Ablage).

Zweitmeinung-Logik: Der Zweitleser bekommt dieselbe Pass-A-Basis und den
identischen eingefrorenen Pass-B-Prompt (nur das Modell unterscheidet sich,
ohne JSON-Mode, dafuer robuste JSON-Extraktion). Er nimmt nicht an den
Ueberarbeitungsrunden und nicht am Fallmemo teil; der Abgleich
(praeferierte Lesart, gemeinsame/exclusive Codes) ist deterministisch
(kein LLM) und wird im Markdown je Sequenz dokumentiert.

Volllauf-Logik (2-MB-Payload-Limit): Lange Interviews werden in Bloecken
an Turngrenzen getrennt ausgewertet; `satz_offset`/`seq_offset` halten die
Satz- und Sequenz-Nummerierung global, `ergebnis_details=false` haelt die
Ergebnisse klein (die volle Analyse steht im Markdown). Das Fallmemo wird
anschliessend in einem eigenen Lauf mit `nur_fallmemo=true` und den
gesammelten `fallmemo_kerns` erzeugt; die Bloecke werden deterministisch
zum Gesamtdokument zusammengesetzt.

## Lokale Entwicklung

```bash
python3 -m unittest discover tests   # 47 Tests, nur stdlib
```

Der Workflow selbst braucht das mistralai-SDK (online), die Module
`preprocess`, `deterministic`, `text_utils` und `render` sind bewusst
SDK-frei und vollstaendig lokal testbar.

## Deployment (Mistral Managed)

1. GitHub App von Mistral (github.com/apps/mistralai) auf diesem Repo
   installieren; in der Studio Console (console.mistral.ai/connectors/github_app)
   verbinden.
2. Deployment erstellen:
   - `github_url`: dieses Repo
   - `revision`: Commit-SHA
   - `build_directory`: `.` (Root, wegen tests/ neben apps/)
   - `dockerfile_path`: `deploy/docker/Dockerfile.worker`
3. Auth im Worker: SA-Token via `MISTRAL_SA_TOKEN_PATH` (kein API-Key);
   das Worker-Image installiert `mistralai-workflows>=3.10`.
4. Testlauf: erst `dry_run: true` (Praeprozessor/Rendering ohne LLM-Kosten),
   dann ein kleiner Realausschnitt (z. B. Sequenz 1 von Kenth).

## Datenschutz

Transkripte werden vom Input an den Workflow uebergeben, nicht ins Repo
gecommitted (siehe .gitignore). Freie Nutzung der Transkripte ist per
Vereinbarung mit den Interviewern dokumentiert (DSGVO).
