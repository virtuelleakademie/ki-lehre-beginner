# Presenter Guide: aktualisieren und rendern

Der Presenter Guide (`presenter-guide.md`, gedruckt als `presenter-guide.pdf`) besteht aus zwei Arten von Inhalt:

| Inhalt | Wo bearbeiten? |
|---|---|
| **Folien-Notizen**: Stichpunkte und Überleitungen (→) zu einzelnen Folien | In den **Speaker Notes** der Folien: `slides/<frage>/index.qmd`, im Block `::: {.notes}` der jeweiligen Folie |
| **Alles andere**: Ablauf, Übungen, Titelfolien, Hintergrund-Abschnitte (`<details>`), Hinweise | Direkt in `notes/presenter-guide.md` |

Im Guide stehen die Folien-Notizen zwischen `<!-- notes:begin … -->` und `<!-- notes:end -->`.
**Diesen Bereich nicht von Hand ändern.** Er wird bei jeder Aktualisierung mit den Speaker Notes überschrieben.

## Voraussetzungen

- [Python](https://www.python.org/) ab Version 3.8 (keine Zusatzpakete nötig)
- [Quarto](https://quarto.org/) (nur für das PDF)
- Google Chrome oder Microsoft Edge (nur für das PDF). Liegt der Browser nicht am Standardort, den Pfad in der Umgebungsvariable `CHROME` angeben (gilt für die aktuelle Terminal-Sitzung):

  ```bash
  # bash (Linux, macOS, Git Bash on Windows)
  export CHROME="/pfad/zu/chrome"
  ```

  ```powershell
  # PowerShell
  $env:CHROME = "C:\Pfad\zu\chrome.exe"
  ```

Alle Befehle im Hauptordner des Repos ausführen.

## 1. Guide aktualisieren

Nach Änderungen an den Speaker Notes:

```bash
python scripts/sync-presenter-notes.py --dry-run
```

Das zeigt, was sich ändern würde, ohne etwas zu schreiben:

- `+`-Zeilen: kommen neu aus den Speaker Notes.
- `-`-Zeilen: würden aus dem Guide verschwinden. Steht dort eine Änderung, die jemand von Hand im Guide gemacht hat, diese zuerst in die Speaker Notes der Folie übertragen.

Passt alles:

```bash
python scripts/sync-presenter-notes.py
```

**Warnungen** des Skripts:

- *„Folie … hat Notes, aber keine Überschrift im Guide“*: Für eine neue Folie fehlt die Überschrift im Guide. Im Abschnitt der Präsentation an der richtigen Stelle eine Zeile ergänzen, nach dem Muster der vorhandenen:
  `#### [10 - Agenten](../slides/frage-2-wozu-kann-ki/index.qmd#p2-f10-agenten)`
  Die ID hinter `#` ist die ID der Folie, also das `{#…}` hinter ihrer Überschrift in der `.qmd`-Datei. Danach das Skript nochmals ausführen.
- *„Guide verweist auf …, Folie existiert nicht (mehr)“*: Die Folie wurde gelöscht oder ihre ID geändert. Die Überschrift im Guide entfernen oder anpassen.

## 2. PDF rendern

```bash
python scripts/sync-presenter-notes.py --pdf
```

Das aktualisiert den Guide (wie oben) und erzeugt danach `notes/presenter-guide.pdf`.
Im PDF sind Überschriften reiner Text (die Links in den Überschriften des Guides entfallen), die übrigen Links führen auf die veröffentlichte Website, und die Hintergrund-Abschnitte sind aufgeklappt.


Gehören zum Ablauf und sind im Repo: `scripts/sync-presenter-notes.py`, `notes/presenter-guide.md`, `notes/presenter-guide.pdf`, diese Anleitung (`notes/README.md`).
Alles andere unter `notes/` ist per `.gitignore` ausgeschlossen.
