# Modul 2: Erhalten, beschädigt, ergänzt

Vorstellung: 13.11.2026 (ASe) · Gemeinsame Lektüre der Sitzung: [Leonard 2008](../Kursbeschreibung.md#leonard-2008); [Jiménez 2017](../Kursbeschreibung.md#jimenez-2017), 79–82; [Coffee et al. 2013](../Kursbeschreibung.md#coffee-2013)

## Leitfrage

Viele Ergänzungen in Editionen stammen gerade aus Parallelstellen. Ein Programm, das ergänzte Wörter wie erhaltene behandelt, „entdeckt“ also Parallelen, die der Editor selbst hineingeschrieben hat. Wie groß ist dieses Problem?

## Programm und Vorführung

Ein Programm, das aus der eBL-ATF mit regulären Ausdrücken für jedes Wort bestimmt, ob es erhalten, beschädigt (#) oder ergänzt ([ ]) ist, und den Anteil ergänzter Wörter je Text berechnet. Vorführung: eine Tafel des Erra-Epos, eingefärbt nach Erhaltungszustand; welche bekannten Erra-Parallelen beruhen ganz oder teilweise auf Ergänzungen?

## Lektüre

- **Methode:** [eBL-ATF-Spezifikation](https://github.com/ElectronicBabylonianLiterature/ebl-api/blob/master/docs/ebl-atf.md); [Knox 2013](../Kursbeschreibung.md#knox-2013)

Vollständige Angaben in der [Kursbeschreibung](../Kursbeschreibung.md#bibliographie).

## Zur Diskussion

Ergänzte Wörter ganz ausschließen oder nur geringer gewichten? Und beschädigte? Wie gehen Papyrologie und griechische Epigraphik mit diesem Zirkel um?

## Prüffall

Marduk-apla-iddina II., RIMB 2 B.6.21.1 Z. 34: zehn beschädigte Zeichen und ein ergänztes ([hi]), wie im Handout.

## Abgabe

Nach der Sitzung, überarbeitet nach den Rückmeldungen: der Programmcode als Python-Modul in diesem Ordner, eine Anleitung zum Ausführen in dieser Datei und eine kurze Notiz dazu, wofür KI-Werkzeuge verwendet wurden.

## Feedback

Aus der Sitzung vom 13.11.2026:

- Schöner Fund: die Suche in den Inschriften von Aphrodisias, bei der sich von den Herausgebern ergänzte Wörter ausschließen lassen. Wichtiger ist aber die bibliographische Recherche: weitere Literatur finden (ACL Anthology, Google Scholar) und besprechen (siehe [Handout 1, Abschnitt 9](../_intro/Handout_1_Erste_Schritte.md#9-fachliteratur-außerhalb-der-altorientalistik-finden)).
- Den Erhaltungszustand nicht mit regulären Ausdrücken bestimmen, sondern aus dem Feld `zustand` der JSON-Daten lesen (siehe [`daten`](../daten/README.md)).
- Den Erhaltungszustand je Wort als Gleitkommazahl (*float*) zwischen 0 und 1 speichern; Markierungen wie `?` und `#` senken den Wert. Die Entscheidungen dokumentieren, z. B. „`?` zählt 50 %“.
- Den Erhaltungszustand Wort für Wort aufnehmen (schon erledigt?).
- Was geschieht mit den Ergänzungen: Werden sie im endgültigen Programm berücksichtigt oder nicht? Dazu Literatur suchen: Wie sind andere Projekte vorgegangen? Eine Möglichkeit wäre, ergänzte Stellen nur dann einzubeziehen, wenn die erhaltenen Wörter ihres Kontexts mit einem anderen Kontext übereinstimmen; so ließe sich beziffern, wie sicher eine Ergänzung ist.
