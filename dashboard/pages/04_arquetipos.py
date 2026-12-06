import sys
from pathlib import Path

import pandas as pd
import streamlit as st

_ROOT = Path(__file__).resolve().parent.parent.parent
_DASH = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(_ROOT))
sys.path.insert(0, str(_DASH))

from nacional_db import get_connection
from i18n import set_lang, t

st.set_page_config(page_title="Arquetipos — Nacional 2026", page_icon="🏆", layout="wide")
set_lang()

conn = get_connection()

_IMAGES_DIR = _DASH / "assets" / "archetype_images"


def _archetype_image(archetype: str) -> Path | None:
    slug = archetype.lower().replace(" ", "_")
    p = _IMAGES_DIR / f"{slug}.jpg"
    return p if p.exists() else None


@st.cache_data(ttl=3600)
def load_archetype_list():
    return pd.read_sql_query(
        "SELECT archetype, COUNT(*) as cnt FROM decks WHERE archetype != 'Unknown' GROUP BY archetype ORDER BY cnt DESC",
        conn,
    )


@st.cache_data(ttl=3600)
def load_archetype_stats(archetype: str):
    row = conn.execute(
        """SELECT COUNT(*) AS mazos,
                  MIN(CASE WHEN position IS NOT NULL THEN position END) AS mejor_pos,
                  ROUND(AVG(CASE WHEN position IS NOT NULL THEN position END), 1) AS pos_prom,
                  SUM(CASE WHEN position <= 8 THEN 1 ELSE 0 END) AS top8,
                  SUM(CASE WHEN position <= 16 THEN 1 ELSE 0 END) AS top16
           FROM decks WHERE archetype = ?""",
        [archetype],
    ).fetchone()
    return tuple(row)


@st.cache_data(ttl=3600)
def load_card_sections(archetype: str):
    total = conn.execute(
        "SELECT COUNT(DISTINCT d.id) FROM decks d JOIN deck_cards dc ON dc.deck_id = d.id WHERE d.archetype = ?",
        [archetype],
    ).fetchone()[0]
    if total == 0:
        return None, None, None, 0

    q_core = """
        SELECT dc.card_name, c.card_type,
               COUNT(DISTINCT dc.deck_id) AS decks,
               ROUND(AVG(dc.quantity), 1) AS avg_qty,
               ROUND(COUNT(DISTINCT dc.deck_id) * 100.0 / ?, 1) AS pct,
               MIN(d.position) AS mejor_pos
        FROM deck_cards dc
        JOIN decks d ON d.id = dc.deck_id
        LEFT JOIN cards c ON c.name = dc.card_name
        WHERE d.archetype = ? AND dc.is_sideboard = 0
        GROUP BY dc.card_name
        HAVING pct > 75
        ORDER BY pct DESC, avg_qty DESC
    """
    q_flex = q_core.replace("HAVING pct > 75", "HAVING pct BETWEEN 25 AND 75")
    q_sb = """
        SELECT dc.card_name, c.card_type,
               COUNT(DISTINCT dc.deck_id) AS decks,
               ROUND(AVG(dc.quantity), 1) AS avg_qty,
               ROUND(COUNT(DISTINCT dc.deck_id) * 100.0 / ?, 1) AS pct,
               MIN(d.position) AS mejor_pos
        FROM deck_cards dc
        JOIN decks d ON d.id = dc.deck_id
        LEFT JOIN cards c ON c.name = dc.card_name
        WHERE d.archetype = ? AND dc.is_sideboard = 1
        GROUP BY dc.card_name
        ORDER BY decks DESC
        LIMIT 20
    """
    core = pd.read_sql_query(q_core, conn, params=[total, archetype])
    flex = pd.read_sql_query(q_flex, conn, params=[total, archetype])
    sb   = pd.read_sql_query(q_sb,   conn, params=[total, archetype])
    return core, flex, sb, total


@st.cache_data(ttl=3600)
def load_all_decks(archetype: str):
    return pd.read_sql_query(
        """SELECT d.position, d.player_name, d.swiss_points, d.pct_vpo, d.pct_jg
           FROM decks d
           WHERE d.archetype = ?
           ORDER BY COALESCE(d.position, 9999)""",
        conn, params=[archetype],
    )


archetypes = load_archetype_list()
is_es = st.session_state.get("lang", "es") == "es"
deck_word = "mazos" if is_es else "decks"

col_sel, col_img = st.columns([3, 1])
with col_sel:
    st.header(t("archetypes_title"))
    selected = st.selectbox(
        t("archetype"),
        archetypes["archetype"].tolist(),
        format_func=lambda a: f"{a}  ({archetypes.loc[archetypes['archetype']==a, 'cnt'].iloc[0]} {deck_word})",
    )
with col_img:
    if selected:
        img_path = _archetype_image(selected)
        if img_path:
            st.image(str(img_path), use_container_width=True)

if not selected:
    st.stop()

stats = load_archetype_stats(selected)
mazos, mejor_pos, pos_prom, top8, top16 = stats

col1, col2, col3, col4, col5 = st.columns(5)
col1.metric(t("decks"), mazos)
col2.metric(t("best_position"), mejor_pos or "—")
col3.metric(t("avg_pos"), f"{pos_prom:.1f}" if pos_prom else "—")
col4.metric(t("top8"), top8)
col5.metric(t("top16"), top16)

st.divider()

RENAME = {
    "card_name": t("card_name"), "card_type": t("type"), "decks": t("decks"),
    "avg_qty": t("avg_copies"), "pct": t("pct_archetype"), "mejor_pos": t("best_pos"),
}
pct_col = t("pct_archetype")
COL_ORDER = [t("card_name"), t("type"), t("decks"), t("avg_copies"), pct_col, t("best_pos")]
COL_CFG = {
    pct_col: st.column_config.ProgressColumn(pct_col, min_value=0, max_value=100, format="%.1f%%")
}

core, flex, sb, total_with_cards = load_card_sections(selected)

if total_with_cards == 0:
    st.info(t("no_lists_arch"))
else:
    st.subheader(t("core_cards"))
    if core is not None and not core.empty:
        st.dataframe(core.rename(columns=RENAME)[COL_ORDER],
                     column_config=COL_CFG, use_container_width=True, hide_index=True)
    else:
        st.info(t("no_core"))

    st.subheader(t("flex_slots"))
    if flex is not None and not flex.empty:
        st.dataframe(flex.rename(columns=RENAME)[COL_ORDER],
                     column_config=COL_CFG, use_container_width=True, hide_index=True)
    else:
        st.info(t("no_flex"))

    st.subheader(t("sb_common"))
    if sb is not None and not sb.empty:
        st.dataframe(sb.rename(columns=RENAME)[COL_ORDER],
                     column_config=COL_CFG, use_container_width=True, hide_index=True)
    else:
        st.info(t("no_sb"))

st.divider()

all_decks = load_all_decks(selected)
st.subheader(f"{t('all_decks_arch')} {selected} ({len(all_decks)})")
all_decks["player_name"] = all_decks["player_name"].str.title()
st.dataframe(
    all_decks.rename(columns={
        "position": t("position"), "player_name": t("player"),
        "swiss_points": t("points"), "pct_vpo": "%VPO", "pct_jg": "%JG",
    }),
    use_container_width=True, hide_index=True,
)
