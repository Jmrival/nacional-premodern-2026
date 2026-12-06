"""Construye nacional2026.db desde el PDF de standings y el txt de decklists.

Uso:
    python ingest/build_db.py
"""

import re
import sqlite3
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from ingest.parse_standings import parse_standings_pdf
from ingest.parse_decks import parse_decks, DeckRecord
from ingest.parse_standings import StandingRow

ROOT = Path(__file__).resolve().parent.parent
STANDINGS_PDF = ROOT.parent / "MTG Premodern" / "Nacional 2026" / "Final Posiciones por puesto premodern.pdf"
DECKS_TXT     = ROOT.parent / "MTG Premodern" / "Nacional 2026" / "nacional_2026_tcdecks.txt"
DB_PATH       = ROOT / "db" / "nacional2026.db"
SCHEMA_PATH   = ROOT / "db" / "schema.sql"

TOURNAMENT_ID   = 12325873
TOURNAMENT_NAME = "Nacional Argentino de Premodern 2026"
TOURNAMENT_DATE = "2026-11-21"


def _normalize(name: str) -> str:
    """Lowercase, strip accents (best-effort), collapse whitespace."""
    import unicodedata
    name = unicodedata.normalize("NFD", name)
    name = "".join(c for c in name if unicodedata.category(c) != "Mn")
    name = re.sub(r"\s+", " ", name).strip().lower()
    return name


def _best_match(pdf_name: str, deck_records: list[DeckRecord]) -> DeckRecord | None:
    """Fuzzy-match a PDF standing name to a deck record by normalized name overlap."""
    norm_pdf = _normalize(pdf_name)
    # 1. Exact match on normalized name
    for d in deck_records:
        if _normalize(d.player_name) == norm_pdf:
            return d
    # 2. First+last token match
    pdf_tokens = set(norm_pdf.split())
    best, best_score = None, 0
    for d in deck_records:
        txt_tokens = set(_normalize(d.player_name).split())
        common = len(pdf_tokens & txt_tokens)
        if common > best_score:
            best_score = common
            best = d
    if best_score >= 2:
        return best
    # 3. First token match
    pdf_first = norm_pdf.split()[0]
    for d in deck_records:
        if _normalize(d.player_name).startswith(pdf_first):
            return d
    return None


def main() -> None:
    conn = sqlite3.connect(DB_PATH)
    conn.executescript(SCHEMA_PATH.read_text(encoding="utf-8"))

    # Tournament
    conn.execute(
        """INSERT OR REPLACE INTO tournaments (id, name, date, player_count, country, city)
           VALUES (?, ?, ?, 108, 'Argentina', 'Buenos Aires')""",
        (TOURNAMENT_ID, TOURNAMENT_NAME, TOURNAMENT_DATE),
    )

    standings = parse_standings_pdf(STANDINGS_PDF)
    decks_data = parse_decks(DECKS_TXT)

    # Build a lookup dict of deck records by normalized player name
    deck_by_norm: dict[str, DeckRecord] = {_normalize(d.player_name): d for d in decks_data}

    matched = unmatched_standings = 0
    all_cards: set[str] = set()

    for s in standings:
        # Insert player
        cur = conn.execute(
            "INSERT INTO players (display_name, pdf_name) VALUES (?, ?)",
            (s.player_name, s.player_name),
        )
        player_id = cur.lastrowid

        # Match to deck record
        deck_rec = _best_match(s.player_name, decks_data)
        archetype = deck_rec.archetype if deck_rec else "Unknown"
        if deck_rec:
            matched += 1
            conn.execute(
                "UPDATE players SET txt_name=? WHERE id=?",
                (deck_rec.player_name, player_id),
            )
        else:
            unmatched_standings += 1

        # Insert deck
        cur2 = conn.execute(
            """INSERT INTO decks (tournament_id, player_id, player_name, archetype,
                                  position, swiss_points, pct_vpo, pct_jg, pct_jgo)
               VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)""",
            (TOURNAMENT_ID, player_id, s.player_name, archetype,
             s.position, s.swiss_points, s.pct_vpo, s.pct_jg, s.pct_jgo),
        )
        deck_id = cur2.lastrowid

        # Insert card lists
        if deck_rec:
            for card in deck_rec.cards:
                all_cards.add(card.name)
                conn.execute(
                    """INSERT OR IGNORE INTO cards (name) VALUES (?)""",
                    (card.name,),
                )
                conn.execute(
                    """INSERT OR REPLACE INTO deck_cards (deck_id, card_name, quantity, is_sideboard)
                       VALUES (?, ?, ?, ?)""",
                    (deck_id, card.name, card.quantity, int(card.is_sideboard)),
                )

    # Also insert decks that exist in txt but NOT in standings (unmatched)
    standings_norm = {_normalize(s.player_name) for s in standings}
    for d in decks_data:
        if _normalize(d.player_name) not in standings_norm:
            # Check if already matched via fuzzy (avoid duplicates)
            already = any(
                _normalize(s.player_name) != _normalize(d.player_name) and
                _best_match(s.player_name, decks_data) == d
                for s in standings
            )
            if not already:
                cur = conn.execute(
                    "INSERT INTO players (display_name, txt_name) VALUES (?, ?)",
                    (d.player_name, d.player_name),
                )
                pid = cur.lastrowid
                cur2 = conn.execute(
                    """INSERT INTO decks (tournament_id, player_id, player_name, archetype)
                       VALUES (?, ?, ?, ?)""",
                    (TOURNAMENT_ID, pid, d.player_name, d.archetype),
                )
                deck_id = cur2.lastrowid
                for card in d.cards:
                    all_cards.add(card.name)
                    conn.execute("INSERT OR IGNORE INTO cards (name) VALUES (?)", (card.name,))
                    conn.execute(
                        """INSERT OR REPLACE INTO deck_cards
                           (deck_id, card_name, quantity, is_sideboard) VALUES (?, ?, ?, ?)""",
                        (deck_id, card.name, card.quantity, int(card.is_sideboard)),
                    )

    # Enrich card_type from premodern.db
    premodern_path = ROOT.parent / "MTG Premodern" / "db" / "premodern.db"
    if premodern_path.exists():
        pm = sqlite3.connect(premodern_path)
        card_names = [r[0] for r in conn.execute("SELECT name FROM cards").fetchall()]
        types = pm.execute(
            f"SELECT name, card_type FROM cards WHERE name IN ({','.join(['?']*len(card_names))}) AND card_type IS NOT NULL",
            card_names,
        ).fetchall()
        pm.close()
        for name, card_type in types:
            conn.execute("UPDATE cards SET card_type=? WHERE name=?", (card_type, name))
        print(f"Card types enriched: {len(types)} / {len(card_names)}")

    # Build meta_summary_cache
    conn.execute("DELETE FROM meta_summary_cache")
    conn.execute(
        """INSERT INTO meta_summary_cache (archetype, deck_count, meta_share_pct, avg_position, top8_count, top16_count)
           SELECT archetype,
                  COUNT(*) AS deck_count,
                  ROUND(COUNT(*) * 100.0 / (SELECT COUNT(*) FROM decks WHERE archetype != 'Unknown'), 1) AS meta_share_pct,
                  ROUND(AVG(CASE WHEN position IS NOT NULL THEN position END), 1) AS avg_position,
                  SUM(CASE WHEN position <= 8 THEN 1 ELSE 0 END) AS top8_count,
                  SUM(CASE WHEN position <= 16 THEN 1 ELSE 0 END) AS top16_count
           FROM decks
           WHERE archetype != 'Unknown'
           GROUP BY archetype
           ORDER BY deck_count DESC"""
    )

    conn.commit()
    conn.close()

    print(f"Standings parsed: {len(standings)}")
    print(f"Deck records parsed: {len(decks_data)}")
    print(f"Matched: {matched} / {len(standings)}")
    print(f"Unmatched from standings: {unmatched_standings}")
    print(f"Unique cards: {len(all_cards)}")
    print(f"DB written to: {DB_PATH}")


if __name__ == "__main__":
    main()
