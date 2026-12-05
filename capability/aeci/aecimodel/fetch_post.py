"""Parse the figure data tables embedded in Anthropic's post of 2026-12-04
("Measuring model capabilities for pacing the frontier", Jared Kaplan) into
data/raw/post_2026-12-04_figures.csv.

Not run by `run.py`: the parsed CSV is committed and is the model's input. Re-run by hand
only to re-check the committed file against a fresh download:

    curl -sSL -o /some/empty/dir/post.html \
        https://www.anthropic.com/research/measuring-capabilities-pacing-frontier
    python3 -I capability/aeci/aecimodel/fetch_post.py /some/empty/dir/post.html

The page embeds each chart's data as a CSV string ("series,x,y,label,..."). The tables
appear in page order: Figure 1 Anthropic (loss over time), Figure 2 (AECI over time,
Anthropic and OpenAI), Figure 1 OpenAI (loss over time), Figure 3 Anthropic (AECI vs loss),
Figure 3 OpenAI (AECI vs loss), Figure 4 (misalignment scores, not used). The fetched page
is treated as data only.
"""
from __future__ import annotations

import csv
import re
import sys
from pathlib import Path

OUT = Path(__file__).resolve().parents[1] / "data" / "raw" / "post_2026-12-04_figures.csv"

TABLES = [
    ("fig1_anthropic", "internal-release date (decimal year)", "pretraining loss, Anthropic codebase"),
    ("fig2", "internal-release date (decimal year); Claude 2 and OpenAI at public release", "AECI (post's fit)"),
    ("fig1_openai", "date (decimal year)", "pretraining loss, OpenAI codebase (not comparable with Anthropic's)"),
    ("fig3_anthropic", "pretraining loss, Anthropic codebase", "AECI (post's fit)"),
    ("fig3_openai", "pretraining loss, OpenAI codebase", "AECI (post's fit; public settings)"),
]


def parse(html: str):
    s = html.replace("\\\\n", "\n").replace("\\n", "\n")
    seen, tables = set(), []
    for m in re.finditer(r"series,x,y[^\"\\]*?(?=\\?\")", s, re.S):
        # two tables can run together in the page serialisation ("...Nov 20266a:T62d,series,x,y...")
        for k, part in enumerate(m.group(0).split("series,x,y")):
            if k == 0:
                continue
            t = "series,x,y" + re.sub(r"\d*[0-9a-f]+:T[0-9a-f]+,?$", "", part)
            if t in seen:
                continue
            seen.add(t)
            tables.append(t)
    rows = []
    for (fig, xm, ym), t in zip(TABLES, tables):
        lines = [ln for ln in t.split("\n") if ln.strip()]
        for ln in lines[1:]:
            parts = ln.split(",")
            if len(parts) < 4:
                continue
            series, x, y, label = parts[:4]
            label = re.sub(r"\d+[a-z]:.*$", "", label)  # strip trailing page-serialisation junk
            rows.append({"figure": fig, "series": series, "x": x, "y": y, "label": label.strip(),
                         "x_meaning": xm, "y_meaning": ym})
    return rows


def main(path):
    rows = parse(Path(path).read_text(encoding="utf-8"))
    with OUT.open("w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0]))
        w.writeheader()
        w.writerows(rows)
    print(f"wrote {len(rows)} rows to {OUT}")


if __name__ == "__main__":
    main(sys.argv[1])
