prompt für das Programm 1. Teil: Seltenheitsgewichtung graphisch darstellen
Erstelle im Verzeichnis 4_seltenheit ein neues Programm mit dem Namen Seltenheitsgewichtung_geordnet.py und gibt das Ergebnis in eine Ausgabedatei Seltenheitsgewichtung_offline.txt.
Erstelle eine Liste aus Lemmata aus den Texten ## I.5 Erra and Išum und ## II.1 The Babylonian Theodizee. Halte die Lemmata nach Text getrennt und schreibe sie untereinander in die oben benannte Ausgabedatei.
Verwende als Datenquelle die Daten aus daten/ebl_korpus_manuskripte.jsonl.gz Verändere die Quelldatei nicht.
Ordne die Lemmata für beide Texte nach Häufigkeit.
Berechne als Seltenheitsgewicht den negativen Logarithmus der relativen Häufigkeit. Schreibe die absolute Gewichtung und das Seltenheitsgewicht neben die Lemmata.
Erzeuge eine graphische Ausgabe, für jeden Text separat als Balkendiagramm und speichere die Ausgabe in eine neue Datei mit dem Namen erra_theodizee.svg ebenfalls im Verzeichnis 4_seltenheit. Beschrifte die Balken mit Lemmata und dem absoluten Häufigkeitswert und dem Seltenheitsgewicht.
Verwende für die Dokumentation diese Datei "READMe_neu.md".

## Ausführen

Vom Projektverzeichnis aus erzeugt

```text
python 4_seltenheit/Seltenheitsgewichtung_geordnet.py
```

die Datei `4_seltenheit/Seltenheitsgewichtung_offline.txt` und die Grafik
`4_seltenheit/erra_theodizee.svg`. Die Ausgabedatei enthält die Lemmata der
beiden Texte getrennt, nach absteigender Häufigkeit sortiert. Ein Lemma wird
pro lemmatisierter Manuskriptzeile höchstens einmal gezählt; das
Seltenheitsgewicht ist `-ln(Häufigkeit / Zahl der lemmatisierten Zeilen)`.
Die SVG-Datei enthält für jeden Text ein eigenes horizontales Balkendiagramm
mit Lemma, absoluter Häufigkeit und Seltenheitsgewicht. Das Programm liest
`daten/ebl_korpus_manuskripte.jsonl.gz` ausschließlich lesend ein.

prompt für das Programm 1. Teil online version: Seltenheitsgewichtung graphisch darstellen, als Datenquelle online auf EBL zugreifen (über die api) oder oracc benutzen aus den Programmen in 3_oracc. Verwende dafür neue Namen: für das Programm Seltenheitsgewichtung_geordnet_online.py, für die Ausgabedatei Seltenheitsgewichtung_online.txt, für die graphische Ausgabe: erra_theodizee_onlin.svg. Verändere die bestehenden Dateien aus der offline-Version nicht.
Lass mich wissen, ob du auf oracc oder EBL direkt zugreifen kannst.

## Online-Version

Der direkte Zugriff auf die öffentliche eBL-API funktioniert. Vom
Projektverzeichnis aus erzeugt

```text
python 4_seltenheit/Seltenheitsgewichtung_geordnet_online.py
```

die Dateien `4_seltenheit/Seltenheitsgewichtung_online.txt` und
`4_seltenheit/erra_theodizee_onlin.svg`. Das Programm lädt die Kapitel
`/api/texts/L/1/5/chapters/Standard%20Babylonian/I` (Erra I) und
`/api/texts/L/2/1/chapters/Standard%20Babylonian/-` (Theodizee) von
`https://www.ebl.lmu.de`. Es zählt die Lemmata je Manuskriptzeile und schreibt
Häufigkeit sowie Seltenheitsgewicht `-ln(relative Häufigkeit)` aus. Der
API-Abruf kann wegen der Kapitelgröße einige Minuten dauern. Die Dateien der
Offline-Version bleiben unverändert.

Programm 2. Teil: Erweitere das Programm um die interaktive Eingabe einzelner Lemmata. 
Verwendung des Programms Seltenheit_Anfrage.py. Dieses Programm nutzt die Datei `4_seltenheit/Seltenheitsgewichtung_offline.txt`, um Antworten auf Anfragen von Lemmata zu geben. Im ersten Schritt wird nach der Eingabe eines Lemmas gefragt, die Ausgabe erhält die Angabe der absoluten und relativen Häufigkeit des Lemmas je Eingabetext. Die Ausgabe erfolgt interaktiv im Terminal.
In Seltenheit_Anfrage.py wird die Basisform ohne römische Homonymnummer erkannt.
Die Groß- und Kleinschreibung spielt bei der Eingabe der Lemmata keine Rolle. 
Passe das Programm bzgl. der Ausgabedatei an.

## Interaktive Lemma-Abfrage

Mit

```text
python 4_seltenheit/Seltenheit_Anfrage.py
```

werden Lemma-Abfragen interaktiv im Terminal ausgeführt. Standardmäßig liest
das Programm `4_seltenheit/Seltenheitsgewichtung_offline.txt`. Es zeigt für
jeden Text die absolute Häufigkeit und die relative Häufigkeit
(`absolute Häufigkeit / Zahl der lemmatisierten Manuskriptzeilen`) sowie das
Seltenheitsgewicht `-ln(relative Häufigkeit)`. Die Suche ignoriert Groß- und
Kleinschreibung und Vokallängezeichen; Eingaben ohne römische Homonymnummer
fassen die passenden Homonyme zusammen. Mit `ende` wird das Programm beendet.

## Bigramm-Abfrage

Starte die interaktive Lemmapaar-Abfrage mit

```text
python 4_seltenheit/Seltenheit_Bigramme.py
```

Nach Eingabe von zwei Lemmata werden die absoluten und relativen Häufigkeiten
je Eingabetext sowie die relative Seltenheit `-ln(relative Häufigkeit)`
angezeigt. Bei Eingabe von `ende` wird der Bericht
`4_seltenheit/Seltenheit_Lemmatapaare.txt` mit allen abgefragten Paaren
geschrieben. Das Balkendiagramm für das zuletzt abgefragte Paar wird als
`4_seltenheit/Lemmapaare_output.svg` gespeichert; es zeigt die absolute
Häufigkeit sowie Beschriftungen mit relativer Häufigkeit und Seltenheitsgewicht.
Beim Lemma-Vergleich werden Vokallängezeichen ignoriert.

Ergänzungen:
Stelle sicher, dass Längezeichen über den Vokalen wie z.B. bei einem a (qātu) oder ein â einen Treffer für den Vokal nicht verhindern. Dies soll für die Programme Seltenheit_Anfrage.py und Seltenheit_Bigramme.py gelten.

Prüfe, teste und optimiere die Programme in 4_seltenheit. Achte auf Übersichtlichkeit im Code.