"""Speaker Notes aus slides/*/index.qmd in notes/presenter-guide.md übernehmen.

Unter jeder Folien-Überschrift im Guide, die auf eine Slide-ID verlinkt
(#### [..](../slides/<deck>/index.qmd#<id>)), wird ein Block

    <!-- notes:begin <id> -->
    ...Speaker Notes...
    <!-- notes:end -->

eingefügt bzw. aktualisiert. Alles ausserhalb dieser Marker bleibt unangetastet.
Inhalte zwischen den Markern werden bei jedem Lauf überschrieben -> dort nicht editieren.

Aufruf (aus dem Repo-Root):
    python scripts/sync-presenter-notes.py --dry-run   # nur anzeigen, was sich ändern würde
    python scripts/sync-presenter-notes.py             # Guide aktualisieren
    python scripts/sync-presenter-notes.py --pdf       # aktualisieren + notes/presenter-guide.pdf erzeugen
Anleitung: notes/README.md
"""
import difflib
import os
import re
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
GUIDE = ROOT / "notes" / "presenter-guide.md"
PDF = GUIDE.with_suffix(".pdf")
SITE = re.search(r"site-url:\s*(\S+)", (ROOT / "_quarto.yml").read_text(encoding="utf-8")).group(1).rstrip("/")
BROWSERS = [
    r"C:\Program Files\Google\Chrome\Application\chrome.exe",
    r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe",
    "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome",
    "/Applications/Microsoft Edge.app/Contents/MacOS/Microsoft Edge",
]

SLIDE_HEAD = re.compile(r"^## .*\{#(p\d+-f\d+[\w-]*)")
GUIDE_HEAD = re.compile(r"^#{2,6} \[.*\]\(\.\./slides/[\w-]+/index\.qmd#(p\d+-f\d+[\w-]*)\)")
FENCE_OPEN = re.compile(r"^:{3,}\s*\S")
FENCE_CLOSE = re.compile(r"^:{3,}\s*$")
NOTES_OPEN = re.compile(r"^:{3,}\s*\{\.notes\}\s*$")
BLOCK = re.compile(r"<!-- notes:begin ([\w-]+) -->\n.*?<!-- notes:end -->\n", re.S)


def extract_notes():
    """{slide_id: notes_text} über alle Decks. Folien ohne Notes fehlen."""
    notes = {}
    for qmd in sorted((ROOT / "slides").glob("*/index.qmd")):
        text = qmd.read_text(encoding="utf-8")
        text = re.sub(r"^[ \t]*<!--.*?-->[ \t]*\n", "", text, flags=re.S | re.M)  # reine Kommentarzeilen
        text = re.sub(r"<!--.*?-->", "", text, flags=re.S)
        # ponytail: Notes auf der Titelfolie (vor dem ersten ## mit ID) werden ignoriert, gibt es aktuell nicht
        sid, buf, depth = None, None, 0
        for line in text.splitlines():
            if buf is not None:  # innerhalb eines Notes-Blocks
                if FENCE_CLOSE.match(line):
                    depth -= 1
                    if depth == 0:
                        text_ = re.sub(r"\n{3,}", "\n\n", "\n".join(buf))
                        notes[sid] = (notes.get(sid, "") + "\n\n" + text_.strip()).strip()
                        buf = None
                        continue
                elif FENCE_OPEN.match(line):
                    depth += 1
                buf.append(line)
            elif m := SLIDE_HEAD.match(line):
                sid = m.group(1)
            elif sid and NOTES_OPEN.match(line):
                buf, depth = [], 1
    return notes


def slide_ids():
    ids = set()
    for qmd in (ROOT / "slides").glob("*/index.qmd"):
        ids |= {m.group(1) for l in qmd.read_text(encoding="utf-8").splitlines() if (m := SLIDE_HEAD.match(l))}
    return ids


def sync(guide, notes, ids):
    guide = BLOCK.sub("", guide)  # alte Blöcke raus, dann frisch einsetzen
    out, seen = [], set()
    for line in guide.splitlines(keepends=True):
        out.append(line)
        m = GUIDE_HEAD.match(line)
        if m:
            sid = m.group(1)
            seen.add(sid)
            if sid in ids:  # auch ohne Notes: leerer Platzhalter
                body = f"\n{notes[sid]}\n\n" if notes.get(sid) else ""
                out.append(f"<!-- notes:begin {sid} -->\n{body}<!-- notes:end -->\n")
    return "".join(out), seen


def for_pdf(md):
    """Überschriften ohne Links, übrige Links auf die veröffentlichte Website; Hintergrund-Abschnitte aufgeklappt."""
    md = re.sub(r"^#{1,6} .*$", lambda m: re.sub(r"\[([^\]]*)\]\([^)]*\)", r"\1", m.group(0)), md, flags=re.M)
    md += "\n\n<style>h1, h2, h3, h4, h5, h6 { color: #000; border-bottom: none; }</style>\n"
    md = md.replace("<details>", "<details open>")
    md = re.sub(r"\]\(\.\./slides/([^)#]*)\.qmd#([^)]*)\)", rf"]({SITE}/slides/\1.html#/\2)", md)  # reveal.js: #/id
    return re.sub(r"\]\(\.\./([^)]*?)\.qmd([^)]*)\)", rf"]({SITE}/\1.html\2)", md)


def render_pdf():
    quarto = shutil.which("quarto") or sys.exit("Quarto nicht gefunden (https://quarto.org).")
    browser = os.environ.get("CHROME") or next(
        (p for p in [shutil.which(n) for n in ("chrome", "google-chrome", "chromium", "msedge")] + BROWSERS
         if p and Path(p).exists()), None)
    if not browser:
        sys.exit("Chrome/Edge nicht gefunden. Pfad in Umgebungsvariable CHROME angeben.")
    # ausserhalb des Projekts rendern, sonst landet die Ausgabe in docs/
    with tempfile.TemporaryDirectory() as tmp:
        md = Path(tmp) / "presenter-guide.md"
        md.write_text(for_pdf(GUIDE.read_text(encoding="utf-8")), encoding="utf-8")
        subprocess.run([quarto, "render", md.name, "--to", "html", "-M", "embed-resources:true", "--quiet"], cwd=tmp, check=True)
        subprocess.run([browser, "--headless=new", "--disable-gpu", "--no-pdf-header-footer",
                        f"--print-to-pdf={PDF}", md.with_suffix(".html").as_uri()],
                       check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    print(f"PDF erzeugt: {PDF.relative_to(ROOT)}")


def main():
    sys.stdout.reconfigure(encoding="utf-8")
    notes, ids = extract_notes(), slide_ids()
    old = GUIDE.read_text(encoding="utf-8")
    new, seen = sync(old, notes, ids)
    for sid in sorted(set(notes) - seen):
        print(f"WARNUNG: Folie {sid} hat Notes, aber keine Überschrift im Guide")
    for sid in sorted(seen - ids):
        print(f"WARNUNG: Guide verweist auf {sid}, Folie existiert nicht (mehr)")

    if new == old:
        print("Guide ist aktuell.")
    elif "--dry-run" in sys.argv:
        diff = difflib.unified_diff(old.splitlines(), new.splitlines(), "Guide jetzt", "Guide nach Sync", lineterm="", n=1)
        print("\n".join(diff))
        print("\n--dry-run: nichts geschrieben. '-' Zeilen gehen verloren, '+' Zeilen kommen aus den Folien.")
        return
    else:
        GUIDE.write_text(new, encoding="utf-8")  # OS-Zeilenenden, passt zu core.autocrlf
        print(f"Guide aktualisiert: {len(notes)} Folien mit Notes.")

    if "--pdf" in sys.argv:
        render_pdf()


if __name__ == "__main__":
    main()
