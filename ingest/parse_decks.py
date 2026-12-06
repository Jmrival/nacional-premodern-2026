"""Parsea nacional_2026_tcdecks.txt → lista de DeckRecord con mainboard + sideboard."""

import re
from dataclasses import dataclass, field
from pathlib import Path


@dataclass
class CardEntry:
    name: str
    quantity: int
    is_sideboard: bool


@dataclass
class DeckRecord:
    player_name: str
    archetype: str
    cards: list[CardEntry] = field(default_factory=list)


def parse_decks(txt_path: str | Path) -> list[DeckRecord]:
    text = Path(txt_path).read_text(encoding="utf-8")
    blocks = [b.strip() for b in text.split("**") if b.strip()]
    decks = []
    for block in blocks:
        lines = [l.strip() for l in block.splitlines() if l.strip()]
        if not lines:
            continue
        header = lines[0]
        # Format: "PlayerName-Archetype" — split on LAST hyphen preceded by a space
        # or the first " - " if present
        if " - " in header:
            player, archetype = header.split(" - ", 1)
        elif "-" in header:
            # Find the split point: archetype is the last segment after last standalone hyphen
            # Use the last "-" that is not inside a word (preceded by space or at word boundary)
            parts = re.split(r"-(?=[A-Z])", header, maxsplit=1)
            if len(parts) == 2:
                player, archetype = parts[0].rstrip(), parts[1].lstrip()
            else:
                # fallback: last hyphen
                idx = header.rfind("-")
                player, archetype = header[:idx].strip(), header[idx+1:].strip()
        else:
            player = header
            archetype = "Unknown"

        in_side = False
        cards = []
        for line in lines[1:]:
            if line.lower() in ("side", "sideboard", "sb:"):
                in_side = True
                continue
            if line.lower() in ("main", "mainboard"):
                in_side = False
                continue
            m = re.match(r"^(\d+)\s+(.+)$", line)
            if m:
                cards.append(CardEntry(
                    name=m.group(2).strip(),
                    quantity=int(m.group(1)),
                    is_sideboard=in_side,
                ))

        decks.append(DeckRecord(player_name=player.strip(), archetype=archetype.strip(), cards=cards))
    return decks


if __name__ == "__main__":
    path = r"E:\Proyectos Claude\MTG Premodern\Nacional 2026\nacional_2026_tcdecks.txt"
    decks = parse_decks(path)
    print(f"Parsed {len(decks)} decks")
    for d in decks[:5]:
        main = sum(c.quantity for c in d.cards if not c.is_sideboard)
        side = sum(c.quantity for c in d.cards if c.is_sideboard)
        print(f"  {d.player_name} | {d.archetype} | main={main} side={side}")
