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