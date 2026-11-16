# Digitale Methoden in der Assyriologie

Blockseminar, LMU München, Wintersemester 2026/27

Termine: 16.10.2026 · 30.10.2026 · 13.11.2026 · 11.12.2026 · 15.01.2027

## Die Aufgabe

Wie lassen sich Zitate und Anspielungen in akkadischen Texten automatisch aufspüren?

Die Philologie hat dafür seit langem ein Kriterium: Eine Entlehnung ist wahrscheinlich, wenn zwei Stellen nicht bloß ein Wort, sondern eine Wendung teilen, und wenn diese Wendung aus seltenen Wörtern oder aus einer seltenen Verbindung gewöhnlicher Wörter besteht. So nennt das Erra-Epos (I 4) den Gott Išum einen, „dessen Hände geeignet sind“, die grimmigen Waffen zu tragen; dasselbe seltene Epitheton, *ša qātāšu asmā*, kehrt in einer Inschrift Assurbanipals wieder (Nr. 197 Rs. 24), die Nergal und Išum nebeneinander nennt. Solche Fälle findet bisher nur, wer beide Texte kennt. Die lemmatisierten Korpora des [Electronic Babylonian Library](https://www.ebl.lmu.de/) (eBL) und von [Oracc](https://oracc.museum.upenn.edu/) erlauben es, die Suche systematisch über Hunderttausende von Zeilen zu führen.

Die Aufgabe ist in Module zerlegt. Jede Teilnehmerin und jeder Teilnehmer entwickelt ein Modul: Literatur dazu lesen (philologische Studien zur Intertextualität und die Methode des Moduls), ein Programm schreiben, die Arbeit in einer Sitzung vorstellen und mit der Gruppe besprechen. Danach kommt das Modul, überarbeitet nach den Rückmeldungen, in dieses Repositorium.

## Mitarbeiten

```
git clone https://github.com/ejimsan/digitale-methode
```

Jedes Modul erhält einen eigenen Ordner mit einer kurzen `README.md` (Fragestellung, Anleitung, Ergebnisse) und dem Programmcode.

## Hinweise zur Modularbeit

- Bei der Literaturrecherche sollten unter anderem abgeleitete Formen, die Definition einer "Zeile" bzw. des relevanten Kontextbereichs und die Frage der Seltenheit berücksichtigt werden.
- Beim Suchen nach relevanten Formen auch nach untergeordneten Wörtern bzw. Subformen achten.
- In Prompts ausdrücklich angeben, dass Tests mitgeschrieben werden sollen.
- Prompts dokumentieren und speichern, damit die Vorgehensweise nachvollziehbar bleibt.
- Module möglichst klein halten; etwa 120 Zeilen pro Datei/Modul sind ein guter Richtwert.

## Offene Fragen

Fragen, die alle Module betreffen und gemeinsam zu klären sind:

- Bis wann ist eine Zeile als Zeile zu betrachten?
- Stammt eine Ergänzung aus einer Parallele, und wie ist der Erhaltungszustand zu berücksichtigen?
- Wie selten ist die Kombination von Wörtern?
- Wie lang ist die Überlappung?
- Gibt es andere Cluster im Text?

## Material

Kursbeschreibung mit Modulen, Zeitplan und Bibliographie: [Kursbeschreibung.md](Kursbeschreibung.md). Das Material der Einführung liegt im Ordner `_intro`. Jedes Modul hat einen eigenen Ordner (`1_konkordanz`, `2_erhaltung`, `3_oracc`, `4_seltenheit`, `5_tesserae`, `6_zufall`, `7_pruefstein`, `8_formeln`) mit Leitfrage, Lektüre und Prüffall; dort kommt auch das fertige Modul hinein.

Die Daten, eine Momentaufnahme von eBL und Oracc, liegen im Ordner [`daten`](daten/).
