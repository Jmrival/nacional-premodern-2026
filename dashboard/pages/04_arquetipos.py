import sys
from pathlib import Path

import pandas as pd
import streamlit as st

_ROOT = Path(__file__).resolve().parent.parent.parent
_DASH = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(_ROOT))
sys.path.insert(0, str(_DASH))

from nacional_db import get_connection

st.set_page_config(page_title="Arquetipos — Nacional 2026", page_icon="🏆", layout="wide")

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

col_sel, col_img = st.columns([3, 1])
with col_sel:
    st.header("Arquetipos")
    selected = st.selectbox(
        "Arquetipo",
        archetypes["archetype"].tolist(),
        format_func=lambda a: f"{a}  ({archetypes.loc[archetypes['archetype']==a, 'cnt'].iloc[0]} mazos)",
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
col1.metric("Mazos", mazos)
col2.metric("Mejor posición", mejor_pos or "—")
col3.metric("Pos. promedio", f"{pos_prom:.1f}" if pos_prom else "—")
col4.metric("Top 8", top8)
col5.metric("Top 16", top16)

st.divider()

# Card sections
RENAME = {
    "card_name": "Carta", "card_type": "Tipo", "decks": "Mazos",
    "avg_qty": "Copias prom.", "pct": "% del arquetipo", "mejor_pos": "Mejor pos.",
}
COL_ORDER = ["Carta", "Tipo", "Mazos", "Copias prom.", "% del arquetipo", "Mejor pos."]
COL_CFG = {
    "% del arquetipo": st.column_config.ProgressColumn(
        "% del arquetipo", min_value=0, max_value=100, format="%.1f%%"
    )
}

core, flex, sb, total_with_cards = load_card_sections(selected)

if total_with_cards == 0:
    st.info("No hay listas disponibles para este arquetipo.")
else:
    st.subheader(f"Cartas centrales — en más del 75% de los mazos")
    if core is not None and not core.empty:
        st.dataframe(core.rename(columns=RENAME)[COL_ORDER],
                     column_config=COL_CFG, use_container_width=True, hide_index=True)
    else:
        st.info("Ninguna carta supera el 75% de inclusión.")

    st.subheader("Slots flex — entre el 25% y 75% de los mazos")
    if flex is not None and not flex.empty:
        st.dataframe(flex.rename(columns=RENAME)[COL_ORDER],
                     column_config=COL_CFG, use_container_width=True, hide_index=True)
    else:
        st.info("No hay cartas en este rango.")

    st.subheader("Sideboard más común")
    if sb is not None and not sb.empty:
        st.dataframe(sb.rename(columns=RENAME)[COL_ORDER],
                     column_config=COL_CFG, use_container_width=True, hide_index=True)
    else:
        st.info("Sin datos de sideboard.")

st.divider()

# All decks in archetype
all_decks = load_all_decks(selected)
st.subheader(f"Todos los mazos de {selected} ({len(all_decks)})")
all_decks["player_name"] = all_decks["player_name"].str.title()
st.dataframe(
    all_decks.rename(columns={
        "position": "Pos.", "player_name": "Jugador",
        "swiss_points": "Pts", "pct_vpo": "%VPO", "pct_jg": "%JG",
    }),
    use_container_width=True, hide_index=True,
)
