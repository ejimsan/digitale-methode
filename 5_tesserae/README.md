# Modul 5: Parallelen finden: Tesserae für das Akkadische

Vorstellung: 11.12.2026 (HG) · Gemeinsame Lektüre der Sitzung: [Wisnom 2019](../Kursbeschreibung.md#wisnom-2019); [Forstall et al. 2015](../Kursbeschreibung.md#forstall-2015)

## Leitfrage

Findet ein einfaches Verfahren nach dem Vorbild von Tesserae (gemeinsame Lemmata zweier Zeilen, gewichtet nach Seltenheit, unabhängig von der Wortfolge) die Anspielungen, die Wisnom und Seri zwischen Anzû, Enūma eliš und Erra beschrieben haben?

## Programm und Vorführung

Ein Programm, das für eine gegebene Zeile alle Zeilen anderer Texte des eBL-Korpus findet, die mindestens zwei Lemmata mit ihr teilen, und sie nach einem Wert ordnet; die Seltenheit der Wörter und ihrer Verbindung berechnet es selbst. Damit nicht Milliarden von Zeilenpaaren verglichen werden müssen, arbeitet es über einen Index, der zu jedem Lemma seine Zeilen kennt. Vorführung: Abfrage beliebiger Zeilen durch die Gruppe.

### Benutzung

Im Projekt-Hauptordner ausführen:

```powershell
python 5_tesserae\Intertextuality.py --text "L 1.0.5.0 Standard Babylonian I" --line 4
```

`--dataset` ist standardmäßig `ebl_korpus`; alternativ sind
`ebl_korpus_manuskripte` und `oracc` möglich. Bei Manuskriptzeilen kann
`--manuskript "K.1282"` die Tafelkennung angeben. `--minimum-shared` setzt die
Mindestzahl gemeinsamer Lemmata (Standard: 2), `--limit` begrenzt die Ausgabe
(Standard: 20), und `--daten` akzeptiert einen abweichenden Datenordner.
Das Programm liest `ebl_korpus.jsonl.gz`, `ebl_korpus_manuskripte.jsonl.gz`
und `oracc.jsonl.gz` aus `daten` und erstellt bei jedem Start einen
Lemma-zu-Zeilen-Index im Arbeitsspeicher. Zeilen desselben eBL-Textes (auch in
der Manuskriptfassung) sowie desselben Oracc-Textes werden nicht als Parallele
ausgegeben.

Der Rang addiert für jedes gemeinsame Lemma die Seltenheit
`-ln(Zeilenhäufigkeit / lemmatisierte Korpuszeilen)` und zusätzlich die
Seltenheit der vollständigen gemeinsamen Lemma-Kombination. Die Beiträge
werden mit der Belegqualität gewichtet: erhalten `1.0`, beschädigt `0.5`,
ergänzt `0.25`; mehrdeutige Oracc-Zuordnungen zählen `0.5`, eindeutige `1.0`.
Pro Lemma und Zeile zählt jeweils der stärkste Beleg. Oracc-Zeilen werden über
die im Datensatz hinterlegten eBL-Lemmata verbunden.

## Lektüre

- **Philologie:** [Wisnom 2019](../Kursbeschreibung.md#wisnom-2019); [Seri 2014](../Kursbeschreibung.md#seri-2014); dazu [Bach 2021](../Kursbeschreibung.md#bach-2021)
- **Methode:** [Coffee et al. 2013](../Kursbeschreibung.md#coffee-2013); [Forstall et al. 2015](../Kursbeschreibung.md#forstall-2015)

Vollständige Angaben in der [Kursbeschreibung](../Kursbeschreibung.md#bibliographie).

## Zur Diskussion

Ist die Zeile die richtige Einheit, oder das Verspaar? Sollen Wortfolge und Abstand zählen? Wie viele Treffer sind bloße Formeln?

## Prüffall

Mindestens eine der von Wisnom 2019 besprochenen Parallelen erscheint unter den ersten zehn Treffern ihrer Zeile.

## Abgabe

Nach der Sitzung, überarbeitet nach den Rückmeldungen: der Programmcode als Python-Modul in diesem Ordner, eine Anleitung zum Ausführen in dieser Datei und eine kurze Notiz dazu, wofür KI-Werkzeuge verwendet wurden.
