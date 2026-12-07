"""Inline generated table row files into main.tex.

XeTeX/Tectonic cannot expand \\input inside a tabular alignment, so the
generated row files (table_*.tex) are substituted literally. Run after
paper/generate_tables.py and any manual table regeneration:

    python paper/inline_tables.py
"""
import pathlib
import re

PAPER = pathlib.Path(__file__).resolve().parent
main = PAPER / "main.tex"
text = main.read_text(encoding="utf-8")
for name in sorted(set(re.findall(r"input\{(table_\w+)\}", text))):
    p = PAPER / f"{name}.tex"
    if p.exists():
        body = p.read_text(encoding="utf-8").rstrip("\n")
        text = text.replace("\\input{" + name + "}", body)
        print("inlined", name)
main.write_text(text, encoding="utf-8")
print("done")
