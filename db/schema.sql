PRAGMA journal_mode=WAL;
PRAGMA foreign_keys=ON;

CREATE TABLE IF NOT EXISTS tournaments (
    id INTEGER PRIMARY KEY,
    name TEXT NOT NULL,
    date DATE NOT NULL,
    player_count INTEGER,
    country TEXT,
    city TEXT
);

CREATE TABLE IF NOT EXISTS players (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    display_name TEXT NOT NULL,
    pdf_name TEXT,
    txt_name TEXT
);

CREATE TABLE IF NOT EXISTS decks (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    tournament_id INTEGER NOT NULL REFERENCES tournaments(id),
    player_id INTEGER REFERENCES players(id),
    player_name TEXT NOT NULL,
    archetype TEXT NOT NULL,
    position INTEGER,
    swiss_points INTEGER,
    pct_vpo INTEGER,
    pct_jg INTEGER,
    pct_jgo INTEGER
);

CREATE INDEX IF NOT EXISTS idx_decks_archetype ON decks(archetype);
CREATE INDEX IF NOT EXISTS idx_decks_position ON decks(position);

CREATE TABLE IF NOT EXISTS cards (
    name TEXT PRIMARY KEY,
    card_type TEXT
);

CREATE TABLE IF NOT EXISTS deck_cards (
    deck_id INTEGER NOT NULL REFERENCES decks(id),
    card_name TEXT NOT NULL REFERENCES cards(name),
    quantity INTEGER NOT NULL CHECK(quantity > 0),
    is_sideboard BOOLEAN NOT NULL DEFAULT 0,
    PRIMARY KEY (deck_id, card_name, is_sideboard)
);

CREATE INDEX IF NOT EXISTS idx_deck_cards_deck ON deck_cards(deck_id);
CREATE INDEX IF NOT EXISTS idx_deck_cards_card ON deck_cards(card_name);

CREATE TABLE IF NOT EXISTS meta_summary_cache (
    archetype TEXT PRIMARY KEY,
    deck_count INTEGER,
    meta_share_pct REAL,
    avg_position REAL,
    top8_count INTEGER,
    top16_count INTEGER
);
