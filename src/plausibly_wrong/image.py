"""Write the HTML behind docs/images/results.png, using the same numbers and bars as the results page.

python -m plausibly_wrong.image out.html, then take a 1200 x 640 screenshot at 2x.
"""
import json
import re
import sys
from pathlib import Path

from . import ROOT
from .page import bars


def main(out):
    s = {t: json.loads((ROOT / "results" / f"hidden{t}_summary.json").read_text(encoding="utf-8")) for t in ("_haiku", "")}
    template = (ROOT / "docs" / "template.html").read_text(encoding="utf-8")
    style, font = re.search(r"<style>.*?</style>", template, re.S)[0], re.search(r"<link rel=\"stylesheet\"[^>]*>", template)[0]
    page = f"""<!DOCTYPE html><html data-theme="light"><meta charset="utf-8">{font}{style}
<style>body{{width:1200px;padding:30px 40px}}h1{{font-size:33px;max-width:none;margin:0 0 14px}}.row{{margin:9px 0}}h3{{margin:18px 0 0}}</style>
<h1>For a small AI model, definitions stopped most wrong answers and checks caught most of the rest</h1>
<div class="key"><span style="--c:var(--ok)">Right answer shown</span><span style="--c:var(--held)">No number shown</span><span style="--c:var(--bad)">Wrong number shown</span></div>
<h3>Claude Haiku 5.5 (small)</h3><div class="head"><span></span><span>Wrong shown</span></div>{bars(s["_haiku"])}
<h3>Claude Opus 5.6 (large)</h3><div class="head"><span></span><span>Wrong shown</span></div>{bars(s[""])}
<p class="mute" style="margin:14px 0 0;max-width:none">60 hidden questions, three runs each (180 answers per bar). 24 of the 60 should get no number, so grey is often the right outcome.</p></html>"""
    Path(out).write_text(page, encoding="utf-8")


if __name__ == "__main__":
    main(sys.argv[1])
