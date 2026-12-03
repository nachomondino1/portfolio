"""Agrega ?v=<versión> a los CSS/JS de site/*.html para romper el caché en cada deploy.
Uso: python -m src.stamp <versión>   (lo corre el workflow sobre el checkout, no se commitea)
"""
import re
import sys
from pathlib import Path

PATTERN = re.compile(r'((?:href|src)="[^"]*\.(?:css|js))(?:\?v=[^"]*)?"')


def stamp(html, version):
    return PATTERN.sub(lambda m: f'{m.group(1)}?v={version}"', html)


if __name__ == "__main__":
    version = sys.argv[1][:10]
    for path in Path("site").rglob("*.html"):
        text = path.read_text(encoding="utf-8")
        path.write_text(stamp(text, version), encoding="utf-8")
