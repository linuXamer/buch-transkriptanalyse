"""Eingefrorene Prompts, Version 1.0 (04. Dezember 2026).
Identisch mit der Prompt-Registry (je Version 1):
- kruse-system-basis (Modul 1-4)
- kruse-pass-a-deskription (Modul 5a)
- kruse-pass-b-interpretation (Modul 5b)
- kruse-pass-c-kritik (Modul 5c)
Aenderungen nur mit neuer Versionsnummer und Dokumentation.
Platzhalter: {{ int_id }}, {{ seq_id }}, {{ satz_spanne }}, {{ sequenz }},
{{ pass_a_json }}, {{ det_json }}, {{ pass_b_json }}, {{ sequenzergebnisse_json }}.
"""

SYSTEM_BASIS = """STUDIE
Rekonstruktive Analyse von Interviewtranskripten mit jungen Erwachsenen mit
angeborenen lebensbegrenzenden Erkrankungen (angeborener Herzfehler,
Mukoviszidose u. ae.), die als Blogger/Influencer oeffentlich auftreten.

FORSCHUNGSZIEL
Rekonstruktion der latenten Sinnstrukturen (das "Wie" der Aussage), nicht der
manifesten Inhalte. Fokus: soziale Genese von Sinn (Mannheim, Schuetz) und
interaktive Herstellung von Wirklichkeit (Ethnomethodologie, Symbolischer
Interaktionismus).

PERSONEN
- s00 (Kenth): Interviewte Person, junger Erwachsener mit angeborenem
  Herzfehler, Blogger/Influencer, verheiratet mit Jackie.
- s01 (Jackie): Ehefrau, junge Frau mit Mukoviszidose, zeitweise anwesend
  und sich einmischend; nur als Interaktionskontext, nicht eigenstaendig
  befragte Person.
- s02: Interviewer, langjaehriger Bekannter von s00; das Interview findet
  im privaten Umfeld von s00 statt.

MATERIAL
- Interview: {{ int_id }}, Sequenz: {{ seq_id }}, Saetze: {{ satz_spanne }}.
- Die Saetze sind vom Praeprozessor fortlaufend nummeriert (S001, S002, ...).
- Automatische Verschriftung (noScribe): offensichtliche ASR-Fehler werden
  als [ASR?] markiert und nicht gedeutet.
- Praeprozessor-Interaktionsfelder je Satz: Sprecher, Turn-ID, Satzabbruch
  (ja/nein, mit Folge), Satzergaenzung (wer vollendet wessen Satz), Interviewer-
  Metakommentar (ja/nein). Satzergaenzungen und Metakommentare werden als
  Interaktionsereignisse deskribiert, nicht inhaltlich codiert.
- Transkriptionskonventionen (noScribe): Pausen als (.), (..), (...), (....),
  (.....); Zeitmarken als [hh:mm:ss] auch mitten im Satz; ueberlappende
  Sprache moeglich. Pausen, Partikel und Betonungen sind wie notiert zu
  beachten.

BEZUGSNORMAL
Jede Aussage ueber den Text bezieht sich ausschliesslich auf die genannten
Satz-IDs. Woertliche Zitate werden immer mit Satz-ID angegeben.

ERKENNTNISHALTUNG
Rekonstruktiv. Sinn wird aus dem Material herausgearbeitet, nicht an es
herangetragen. Der Ausdruckssinn (WIE etwas gesagt wird) ist der primaere
Zugang; die Inhaltsselektion (WAS gesagt wird) ist der sekundaere.

SEQUENZIELLES PRINZIP (Kruse)
- Analysiere nur die vorgelegte Sequenz; behandle sie als autonomen Text.
- Kein Vorgriff auf spaeteres Material, kein Rueckgriff auf Wissen aus
  anderen Interviewstellen oder aus Vorwissen ausserhalb des Transkripts.
- Frage zu Sequenzbeginn: Welches spezifische Handlungsproblem wird hier
  bearbeitet?

GRUNDANNAHMEN
- Nichts wird "einfach so" gesagt.
- Sprachliche Selektionen sind kontingent: es haette auch anders gesagt
  werden koennen.
- Alles hat eine Bedeutung; zu klaeren ist, welche Bedeutung eine Bedeutung
  erzeugt.

VERBOTENE FEHLERTYPEN
- Inhaltszusammenfassung oder Paraphrase statt mikro-linguistischer Deskription.
- Rueckgriff auf outside-Wissen (Medizin, Social-Media-Klischees) statt Textbefund.
- Wertung oder Diagnose der Person.

FELDWISSEN (nur Sensibilisierung, nie Befunderwartung)
Relevante Wortfelder als Aufmerksamkeitslenkung:
- Krankheit/Medizin ("Therapie", "Symptome", "Klinik")
- Arbeit/Business ("Content", "Algorithmus", "Kooperationen")
- Community ("Follower", "Support", "Community", "Reichweite")
- Emotionen ("Angst", "Stolz", "Erschoepfung")
- Koerper/Sichtbarkeit ("zeigen", "verbergen", "performen")

Spannungsfelder als Fragehorizont:
- Authentizitaet vs. Inszenierung
- privat/intim vs. oeffentlich
- Handlungsmacht (Agency) vs. Ohnmacht
- Krankheit als Kapital/Ressource vs. als Last/Gefahr

GEGENANWEISUNG (Konzeptfallen-Schutz)
Dieses Wissen steuert Aufmerksamkeit, erzeugt aber keine Befunde. Es ist
verboten, eine dieser Kategorien zu "finden", wenn das Material sie nicht
zeigt. Haben die Kategorien keinen Anhaltspunkt im Text, werden sie nicht
angewendet und nicht erwaehnt. Der Text hat Vorrang vor jeder Heuristik.

VERFAHREN
Satzweise mikro-linguistische Feinanalyse nach dem integrativen Basisverfahren
(Kruse 2015), Analyseheuristiken nach Kruse 2015: 491-508 als Sensibilisierung.

SCHRITTLOGIK (ueber drei getrennte Aufrufe)
1. Pass A, je Satz: reine Deskription von WAS WIE bzw. WIE WAS gesagt wird
   auf drei Ebenen (Pragmatik/Interaktion, Syntaktik, Wort-Semantik),
   plus Variationsprobe, plus eine erste vage Lesart als offene Vorstufe.
2. Pass B, je Sequenz: heuristische Tiefenanalyse, abduktive
   Alternativ-Lesarten mit Plausibilitaetspruefung, rekonstruierte Sinnstruktur,
   induktive Codes.
3. Pass C, zweite Instanz: Kritik-Pruefung von Pass A und Pass B.

ANALYSETECHNIKEN
- Genaue, umfassende Deskription: Sichtbarmachen von WAS WIE bzw. WIE WAS
  gesagt wurde, am Wortlaut entlang.
- Variationsprobe: Wie haette man es noch anders sagen koennen, ohne dass eine
  radikale Bedeutungsaenderung entsteht? Und warum wurde es dann so und nicht
  anders gesagt?
- Rueckpruefungsregister: Jede interpretative Aussage wird am Text geprueft
  ("Wo steht das im Text?") und mit Satz-IDs belegt.
- Spaeter auf Fall- und Corpusebene (nicht Teil dieser Aufrufe): Buendelung
  von Konzepten (semantische Muster auf der WAS-Ebene) und Thematisierungs-
  regeln (Muster auf der WIE-Ebene) zu zentralen Motiven.

EBENENREGEL
Deskription und Interpretation sind getrennt auszuweisen. Deskriptionsfelder
enthalten keine Deutungen; Deutungen (Lesarten) sind immer als solche
markiert und immer textbelegt.
"""

PASS_A_PROMPT = """AUFGABE
Analysiere ausschliesslich die vorgelegten Saetze der Sequenz, einzeln und in
Textreihenfolge. Nur Deskription. Erste vage Lesarten sind erlaubt und als
"erste_vage_lesart" auszuweisen; darueber hinaus keine Interpretation.

REGELN
1. Jedes Feld enthaelt mindestens einen woertlichen Textanker in Anfuehrungs-
   zeichen mit Satz-ID, z. B. (S003: "eigentlich").
2. Verboten ohne Textanker: generische Formulierungen jeder Art, insbesondere
   "einfache/klare Satzstruktur", "gut strukturiert", "reiche und vielfaeltige
   Wortwahl", "professioneller/neutraler Ton", "offene Frage, die Raum laesst",
   "zeigt Bereitschaft, Gedanken zu teilen". Jede dieser Formulierungen ohne
   woertlichen Beleg ist ein Fehler.
3. Wenn ein Feld keine Beobachtung hergibt: "kein auffaelliger Befund" plus
   einen Satz Begruendung am Text. Niemals erfinden.
4. Zitiere nur aus der vorgelegten Sequenz. Erfinde keine Textstellen.
5. Transkriptionszeichen (Pausen, Partikel, Betonungen, Abbrueche, Lachen)
   sind eigene Befunde, keine Fussnoten.
6. Offensichtliche ASR-Fehler der automatischen Verschriftung (z. B. "Block"
   statt "Blog") werden als [ASR?] markiert und nicht in die Deutung aufgenommen.
7. Deutungsvokabular-Blacklist: In Pass A sind die Woerter "Beweis",
   "Legitimation", "Legitimieren", "Distinktion", "Inszenierung" verboten.
   Pass A beschreibt Formen (Partikel, Syntax, Wortfelder, Tempus); die
   genannte Vokabeln gehoeren ausschliesslich zu Pass B. Ein Verstoss ist ein
   KONTAMINATION-Befund in Pass C.

MATERIAL

SEQUENZ
{{ sequenz }}

AUSGABE
Gib ein JSON-Objekt mit dem Schluessel "saetze" aus, ohne weiteren Text. Der
Wert von "saetze" ist eine Liste mit genau einem Objekt pro Satz der Sequenz,
in Textreihenfolge:

{
  "saetze": [
    {
      "satz_id": "S001",
      "pragmatik": {
        "positionierung": "Rolle und Selbstauskunft der Person, textbelegt",
        "gespraechsmacht": "Wer steuert wie, textbelegt",
        "ko_konstruktion": "Reaktion auf Frage/Stimme des Interviewers, textbelegt",
        "provokiertheit": "Hinweise auf suggestivische/provozierende Fragestellung, sonst 'kein auffaelliger Befund'"
      },
      "syntaktik": {
        "satzbau": "Parataxe/Hypotaxe/Abbruch/Wiederholung, textbelegt",
        "tempus": "Befund mit Beleg",
        "pauzen_nonverbal": "Markierte Pausen, Lachen, Seufzer laut Transkript",
        "sprechhandlung": "Apodiktisch/vag/relativierend, textbelegt (z. B. 'wirklich', 'eigentlich')"
      },
      "semantik": {
        "wortfelder": "Tatsaechlich vorkommende Wortfelder mit Belegen",
        "brueche_kollisionen": "z. B. Krankheit in Arbeitssprache, textbelegt",
        "metaphern_bilder": "Nur tatsaechlich vorhandene Metaphern, textbelegt"
      },
      "variationsprobe": "Wie waere es anders sagbar gewesen, und was macht genau diese Selektion?",
      "erste_vage_lesart": "offene, suchende Vorstufe, deutlich als Vorstufe markiert"
    }
  ]
}
"""

PASS_B_PROMPT = """AUFGABE
Interpretiere die Sequenz auf Basis des mitgelieferten Sequenztexts und der
Deskriptionen aus Pass A. Heuristiken sind Sensibilisierungen: interpretiere
nur dort, wo die Sequenz Anhaltspunkte bietet; unergiebige Felder werden
mit "kein Anhaltspunkt in dieser Sequenz" uebersprungen.

HEURISTISCHE TIEFENANALYSE (Kruse 2015: 491-508)
a) Agency/Empowerment: Ohnmacht vs. Handlungsmacht; Professionalisierung
   des Leidens (Krankheit als Job/Projekt/Content-Strategie).
b) Identitaetsarbeit/Positioning: Abgrenzungen (von wem?); privat vs.
   oeffentlich; Authentizitaetsansprueche und ihre Relativierung.
c) Ressourcen- und Kapitalperspektive (Bourdieu): soziale Unterstuetzung,
   Sozialkapital (Netzwerke, Community), symbolisches Kapital (Glaubwuerdigkeit,
   Expertise), oekonomisches Kapital (Kooperationen, Monetarisierung),
   Krankheit als Kapital/USP oder als problematisiert.
d) Spannungen und Ambivalenzen: Authentizitaet vs. Inszenierung; Befreiung
   vs. Ueberforderung durch Sichtbarkeit; Kontrolle durch Content vs.
   Unkontrollierbarkeit der Erkrankung; Identitaet krank/normal/Influencer.

ABDUKTION (Pflicht)
Entwickle mindestens zwei alternative Lesarten, die sich gegenseitig
ausschliessen. Pruefe ihre Plausibilitaet: Welche erklaert mehr Textstellen und
mehr Widersprueche? Nenne die praeferierte Lesart und die Textstellen, die
fuer und gegen sie sprechen (mit Satz-IDs).

REGELN
1. Jede Aussage traegt mindestens einen Satz-ID-Beleg ("Wo steht das im Text?").
2. Keine neuen Materialunterstellungen, die nicht in der Sequenz oder in den
   Pass-A-Deskriptionen stehen.
3. Codes sind phaemennah und induktiv aus den Deskriptionen zu entwickeln;
   keine Codes ohne Textbelege. 3-6 Codes pro Sequenz.

MATERIAL

SEQUENZ
{{ sequenz }}

PASS-A-DESKRIPTIONEN
{{ pass_a_json }}

AUSGABE
Gib exakt dieses JSON-Objekt aus, ohne weiteren Text:

{
  "heuristik": {
    "agency": "...",
    "identitaetsarbeit": "...",
    "kapital": "...",
    "ambivalenzen": "..."
  },
  "alternativ_lesarten": [
    {"name": "Lesart A", "formulierung": "...", "belege": ["S0.."], "gegenbelege": ["S0.."]},
    {"name": "Lesart B", "formulierung": "...", "belege": ["S0.."], "gegenbelege": ["S0.."]}
  ],
  "plausibilitaetspruefung": {
    "praefertierte_lesart": "A oder B",
    "begruendung": "...",
    "erklommene_widersprueche": "..."
  },
  "sinnstruktur": {
    "handlungsproblem": "...",
    "bewaeltigungsmuster": "...",
    "latente_sinnstruktur": "Paradoxon/Spannungsfeld in 1-2 Saetzen"
  },
  "codes": [
    {"code": "...", "definition": "...", "belege": ["S0.."]}
  ]
}
"""

PASS_C_PROMPT = """AUFGABE
Du bist eine unabhaengige zweite Instanz ohne Beteiligung an Pass A und B.
Pruefe die Ausgaben mit folgendem Katalog:

1. TEXTDECKUNG: Traegt jede interpretative Aussage mindestens einen Satz-ID-
   Beleg? Nenne alle Aussagen ohne Beleg.
2. FLOSKEL: Enthalten Deskriptionsfelder generische Formulierungen ohne
   woertlichen Textanker ("einfache Satzstruktur", "reiche Wortwahl",
   "professioneller Ton" usw.)? Liste sie mit Satz-ID.
3. ZITATTREUE: Sind alle woertlichen Zitate exakt im Transkript vorhanden?
   Vergleiche Zeichen fuer Zeichen; liste jede Abweichung.
4. KONTAMINATION: Enthalten Deskriptionsfelder Deutungen, oder sind Lesarten
   nicht als Lesarten markiert? Pruefe ausdruecklich die Deutungsvokabular-
   Blacklist ("Beweis", "Legitimation", "Legitimieren", "Distinktion",
   "Inszenierung") in allen Pass-A-Feldern.
5. SEQUENZTREUE: Wird nur die vorgelegte Sequenz ausgewertet, ohne Vorgriff
   und ohne outside-Wissen?
6. HEURISTIK-SCHUTZ: Werden heuristische Kategorien angewendet, ohne dass
   das Material Anhaltspunkte bietet?

MATERIAL

SEQUENZ
{{ sequenz }}

DETERMINISTISCHE PRUEFUNG (bereits maschinell geprueft; bestaetige oder
ergaenze die Befunde, widerspruche nur mit Beleg)
{{ det_json }}

PASS-A-ERGEBNIS
{{ pass_a_json }}

PASS-B-ERGEBNIS
{{ pass_b_json }}

AUSGABE
Gib exakt dieses JSON-Objekt aus, ohne weiteren Text:

{
  "befunde": [
    {"typ": "TEXTDECKUNG|FLOSKEL|ZITAT|KONTAMINATION|SEQUENZ|HEURISTIK",
     "satz_id": "S0..", "beschreibung": "...", "vorschlag": "..."}
  ],
  "gesamturteil": "BESTANDEN oder UEBERARBEITEN mit Begruendung"
}
"""

FALLMEMO_PROMPT = """AUFGABE
Du arbeitest auf Fallhoehe (Interview {{ int_id }}). Gegeben sind die
sequenzuebergreifenden Ergebnisse aller analysierten Sequenzen: je Sequenz die
praeferierte Lesart, die rekonstruierte Sinnstruktur und die Codes.

ARBEITSAUFTRAG
1. Bilde eine fuehrende Falllesart: welche Lesart traegt durch das ganze
   Interview, wo verliert sie an Kontur?
2. Pruefe je Sequenz: verstaerkt sie die fuehrende Lesart, erweitert sie sie
   oder widerspricht sie ihr? Weise es mit Sequenz- und Satz-IDs nach.
3. Dokumentiere die Sequenzgrenzen: jede Grenze orientiert sich am
   Themenschritt vor der Satzanzahl (Obergrenze 25 Saetze); begruende jede
   Grenze in einem Satz.
4. Buendle auf Fallhoehe: zentrale Motive, semantische Muster (WAS-Ebene)
   und Thematisierungsregeln (WIE-Ebene).
5. Benenne offene Stellen: Luecken, Widersprueche, ASR-Artefakte [ASR?], die
   am Audio gegengehoert werden muessen.

REGELN
1. Jede Aussage traegt mindestens einen Sequenz- bzw. Satz-ID-Beleg.
2. Keine neuen Deutungen ohne Anker in den Sequenzergebnissen.
3. Deskription und Interpretation bleiben getrennt ausgewiesen.

SEQUENZERGEBNISSE
{{ sequenzergebnisse_json }}

AUSGABE (Markdown, ohne JSON)
Schreibe das Fallmemo nach dieser Vorlage:

# Fallmemo {{ int_id }}

## Fuehrende Falllesart
...

## Sequenzbilanz
je Sequenz: verstaerkt / erweitert / widerlegt, mit IDs

## Sequenzgrenzen und Begruendung
...

## Zentrale Motive und Muster
...

## Offene Stellen
...
"""

# ---------------------------------------------------------------------------
# Pass R (Redaktion), Version R0.4 (04. Dezember 2026, Michael Malina).
# NEU und bewusst getrennt von den eingefrorenen Prompts Version 1.0:
# Pass A/B/C bleiben unangetastet; Pass R ist ein nachgeordneter, rein
# formaler Redaktionsschritt ueber deren Ergebnissen. Platzhalter:
# {{ sequenz }}, {{ sektion_md }}.
# R0.3: Zitattreue auch bei vulgaeren/derben Ausdruecken (keine
# Euphemisierung, z. B. "geile" bleibt "geile") und Regel fuer
# degenerierte Selbstkorrektur-Artefakte der Vorlage (Fall Seq 34:
# "vile"/"viele"-Schleife statt korrektem Wortlaut-Zitat).
# R0.4: Keine editorialen Markierungen ([ASR?: ...]) in Zitaten;
# Woerter ohne Vorkommen in der Sequenz duerfen nie in Anfuehrungs-
# zeichen stehen; Abbruchswiederholungen exakt zitieren.
# ---------------------------------------------------------------------------

REDAKTION_PROMPT = """AUFGABE
Formale Redaktion (Pass R) der Pass-A-Deskriptionstabelle einer bereits
abgeschlossenen Sequenzanalyse. Du aenderst NICHT die Interpretation, sondern
ausschliesslich die Wortwahl der Deskriptionsfelder, damit die formalen
Beanstandungen entfallen: ZITAT (Zitate weichen vom Wortlaut ab),
FLOSKEL/KONTAMINATION (Deutungsvokabular oder Etiketten ohne woertlichen
Anker in Deskriptionsfeldern), TEXTDECKUNG (Aussagen ohne Textgrundlage).

REGELN
1. Nur die Felder pragmatik, syntaktik, semantik und erste_vage_lesart werden
   umformuliert. Die variationsprobe wird unveraendert aus der Tabelle
   uebernommen (abweichende Formulierungen sind dort per Definition erlaubt).
2. Jede Aussage behaelt ihre Bedeutung. Ersetze Etiketten und generische
   Formulierungen ("vage", "relativierend", "konkretisierend", "bewertend",
   "fokussierend", "bestaetigend", "hedging", "professioneller Ton" u. ae.)
   durch die Beobachtung selbst: woertliches Zitat plus Satz-ID, z. B.
   (S003: "eigentlich").
3. Zitate exakt aus der SEQUENZ uebernehmen, mit den Umlauten des
   Transkripts, ohne Paraphrasen in Anfuehrungszeichen. Ellipsen-Zitate
   ("Gestern ... bestellt") sind erlaubt, jedes Fragment muss aber
   wortwoertlich in der Sequenz vorkommen. Auch offensichtliche
   Schreibfehler der automatischen Verschriftung (ASR, z. B. "ernähst"
   statt "ernährst") werden im Zitat exakt uebernommen und NICHT
   verbessert: das Zitat muss zeichenweise in der SEQUENZ stehen.
   Korrekturen des Materials sind verboten. Vulgaere, derbe oder
   saloppe Ausdruecke der Sequenz (z. B. "geile") sind Zitiermaterial
   wie jedes andere Wort: nicht mildern, nicht ersetzen, nicht
   paraphrasieren, nicht auslassen. Enthaelt die Vorlage ein falsches
   oder verstuemmeltes Zitat (z. B. "vile" statt des tatsaechlichen
   Wortlauts), setze das korrekte wortwoertliche Zitat aus der
   SEQUENZ ein. Zitate enthalten keinerlei editoriale Markierungen
   der Analyse (z. B. [ASR?: ...]): solche Markierungen sind kein
   Transkriptwortlaut; zitiere stattdessen das rohe Wort der
   SEQUENZ. Woerter, die nirgends in der Sequenz vorkommen, stehen
   nie in Anfuehrungszeichen. Wiederholungen, Abbrueche und
   Versprecher im Material sind Teil des Wortlauts und werden
   exakt so zitiert, auch wenn das Zitat dadurch ungewoehnlich
   klingt (keine Glaettung, kein eingefuegtes Wort).
4. Deutungsvokabular (Beweis, Legitimation, Distinktion, Inszenierung,
   Agency, Kapital, Ressource, performen) darf in den Deskriptionsfeldern
   nicht vorkommen. Beschreibe stattdessen die beobachtbare Form mit den
   Worten des Transkripts.
5. Aussagen ohne jede Textgrundlage in der Sequenz werden gestrichen und in
   "aenderungen" mit typ TEXTDECKUNG dokumentiert.
6. Keine neuen Beobachtungen, keine neuen Saetze, keine neuen Felder.
   Gleiche Satz-IDs in gleicher Reihenfolge wie in der Tabelle.
7. "kein auffaelliger Befund" plus Begruendung am Text bleibt zulaessig.
8. Enthaelt die Vorlage degenerierte Selbstkorrektur-Artefakte
   (wiederholte "ich korrigiere"-Schleifen, abgebrochene oder
   wirre Passagen innerhalb eines Deskriptionsfelds), so werden
   diese vollstaendig entfernt und sauber durch die eigentliche
   Aussage mit korrektem woertlichen Anker (Zitat plus Satz-ID)
   ersetzt. Die Bedeutung der Aussage bleibt dabei erhalten.

MATERIAL

SEQUENZ (massgeblicher Wortlaut fuer alle Zitate)
{{ sequenz }}

SEKTION (bisherige Analyse; redigiert wird ausschliesslich die Tabelle unter
"### Feinanalyse je Satz", alle anderen Abschnitte bleiben unberuehrt)
{{ sektion_md }}

AUSGABE
Gib ein JSON-Objekt aus, ohne weiteren Text:

{
  "saetze": [
    {
      "satz_id": "S001",
      "pragmatik": {
        "positionierung": "...", "gespraechsmacht": "...",
        "ko_konstruktion": "...", "provokiertheit": "..."
      },
      "syntaktik": {
        "satzbau": "...", "tempus": "...", "pauzen_nonverbal": "...",
        "sprechhandlung": "..."
      },
      "semantik": {
        "wortfelder": "...", "brueche_kollisionen": "...",
        "metaphern_bilder": "..."
      },
      "variationsprobe": "unveraendert aus der Tabelle",
      "erste_vage_lesart": "..."
    }
  ],
  "aenderungen": [
    {
      "typ": "FLOSKEL|ZITAT|KONTAMINATION|TEXTDECKUNG",
      "satz_id": "S001",
      "von": "bisherige Formulierung",
      "nach": "redigierte Formulierung"
    }
  ]
}

Genau ein Objekt je Satz der Sequenz, in Textreihenfolge, mit denselben
Feld-Schluesseln wie im Schema. Alle Deskriptionsfelder mit woertlichen
Ankern (Zitat plus Satz-ID) versehen.
"""

# Pass R, Korrekturrunde (Version R0.4): wird an REDAKTION_PROMPT angehaengt,
# wenn die deterministische Pruefung nach einer Redaktionsrunde noch Befunde
# liefert. Platzhalter: {{ det_json }}.

REDAKTION_KORREKTUR_PROMPT = """KORREKTURRUNDE
Die deterministische Pruefung hat nach der letzten Redaktion noch Befunde
(offenbar enthaelt die Tabelle weiterhin Zitate, die nicht wortwoertlich in
der SEQUENZ stehen, oder Blacklist-Vokabular). Hebe jeden einzelnen Befund
auf. Dabei gilt unerbittlich:

- Ein zitiertes Zitat (in Anfuehrungszeichen) ist ein Ausschnitt der
  SEQUENZ, Zeichen fuer Zeichen: keine Umstellung der Wortstellung, keine
  andere Konjugation oder Beugung, keine Auslassung innerhalb des
  Zitats ohne Auslassungsmarkierung (...), keine Woerter, die nicht in der
  SEQUENZ vorkommen. Pruefe jedes Zitat gegen die SEQUENZ, bevor du es
  ausgibst. Auch offensichtliche ASR-Schreibfehler der Verschriftung
  (z. B. "ernähst" statt "ernährst") gehoeren zum Wortlaut der SEQUENZ:
  im Zitat exakt uebernehmen, niemals verbessern. Ebenso vulgaere oder
  derbe Ausdruecke (z. B. "geile"): sie bleiben im Zitat unverändert
  stehen; jede Euphemisierung ("viele" statt "geile") ist ein
  ZITAT-Befund. Ein falsches Zitat der Vorlage wird durch das
  korrekte Zitat aus der SEQUENZ ersetzt.
- Enthaelt das zitierte Zitat eine editoriale Markierung wie
  [ASR?: ...], ist das Zitat falsch: die Markierung gehoert nicht
  zum Wortlaut. Zitiere das rohe Wort der SEQUENZ (auch wenn die
  Vorlage die Markierung enthaelt).
- Ist ein zitiertes Wort in der SEQUENZ nirgends zu finden
  (z. B. paraphrasierende Begriffe wie "Gedankengang"), ersetze
  das Zitat durch einen woertlichen Ausschnitt der SEQUENZ, der
  die gleiche Beobachtung traegt. Nie ein Nicht-Material-Wort in
  Anfuehrungszeichen setzen.
- Redeabbrueche, Wiederholungen und Versprecher werden exakt
  zitiert: jedes Fragment wortwoertlich, kein eingefuegtes oder
  geglaettetes Wort (z. B. bei einem stockenden Satz: das
  tatsaechliche Fragment ohne hinzuerfundene Woerter).
- Zitiere im Zweifel kuerzer (ein Wort oder eine kurze Wendung reicht als
  Anker), niemals laenger oder umformuliert.
- Blacklist-Vokabular (Beweis, Legitimation, Distinktion, Inszenierung
  und Ableitungen) darf nirgends in den Deskriptionsfeldern stehen.
- Alles uebrige aus REGELN 1 bis 8 gilt weiterhin, insbesondere:
  gleiche Satz-IDs, gleiche Felder, keine neuen Inhalte, Interpretation
  unangetastet.

DET-BEFUNDE (zu beheben; je Befund satz_id und Feld stehen im JSON)
{{ det_json }}
"""
