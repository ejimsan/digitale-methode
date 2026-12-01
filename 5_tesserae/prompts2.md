# Prompt und Antwort

## Prompt

Wie implementiere ich das Programm Intertextuality

## Antwort

Das Programm ist in [Intertextuality.py](./Intertextuality.py) bereits implementiert. Der Aufbau ist:

1. **Korpus laden:** `read_jsonl` liest die komprimierten JSONL-Dateien. Ungültiges JSON meldet einen Fehler mit Dateiname und Zeilennummer.
2. **Lemmata gewichten:** `lemma_weights` gewichtet Belege nach Textzustand und – bei Oracc – nach Zuordnungssicherheit.
3. **Index aufbauen:** `CorpusIndex.build` erstellt eine Zuordnung von jedem Lemma zu den Korpuszeilen, in denen es vorkommt.
4. **Parallelen suchen und ordnen:** `search` findet Zeilen mit mindestens zwei gemeinsamen Lemmata. Seltene Lemmata und seltene Kombinationen erhalten höhere Werte; Treffer aus demselben Text werden ausgeschlossen.
5. **Über die Kommandozeile ausführen:** `argparse` nimmt Text, Zeile und Optionen wie Trefferlimit entgegen.

Vom Projekt-Hauptordner aus startest du es zum Beispiel so:

```powershell
python 5_tesserae\Intertextuality.py --text "L 1.0.2.0 Standard Babylonian IV" --line 32 --limit 10
```

Ich habe diesen Aufruf ausgeführt: Das Programm indexierte alle drei Korpora und gab zehn Parallelen aus. Weitere Optionen und die Gewichtung erklärt die [README.md](./README.md).
