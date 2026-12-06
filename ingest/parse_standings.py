"""Parsea el PDF de standings del Nacional Argentino de Premodern 2026."""

import re
from dataclasses import dataclass
from pathlib import Path
from typing import Optional

try:
    import pdfplumber
except ImportError:
    raise ImportError("pip install pdfplumber")


@dataclass
class StandingRow:
    position: int
    player_name: str
    swiss_points: int
    pct_vpo: Optional[int] = None
    pct_jg: Optional[int] = None
    pct_jgo: Optional[int] = None


_ROW_PATTERN = re.compile(
    r"^(\d+)\s+(.+?)\s+(\d+)\s+(\d+)\s+(\d+)\s+(\d+)\s*$"
)


def parse_standings_pdf(pdf_path: str | Path) -> list[StandingRow]:
    rows = []
    with pdfplumber.open(str(pdf_path)) as pdf:
        for page in pdf.pages:
            text = page.extract_text() or ""
            for line in text.splitlines():
                line = line.strip()
                m = _ROW_PATTERN.match(line)
                if m:
                    rows.append(StandingRow(
                        position=int(m.group(1)),
                        player_name=m.group(2).strip(),
                        swiss_points=int(m.group(3)),
                        pct_vpo=int(m.group(4)),
                        pct_jg=int(m.group(5)),
                        pct_jgo=int(m.group(6)),
                    ))
    return sorted(rows, key=lambda r: r.position)


if __name__ == "__main__":
    import sys
    path = sys.argv[1] if len(sys.argv) > 1 else \
        r"E:\Proyectos Claude\MTG Premodern\Nacional 2026\Final Posiciones por puesto premodern.pdf"
    rows = parse_standings_pdf(path)
    print(f"Parsed {len(rows)} standings rows")
    for r in rows[:10]:
        print(r)
