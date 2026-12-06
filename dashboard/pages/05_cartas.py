import sys
from pathlib import Path

import pandas as pd
import plotly.express as px
import streamlit as st

_ROOT = Path(__file__).resolve().parent.parent.parent
_DASH = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(_ROOT))
sys.path.insert(0, str(_DASH))

from nacional_db import get_connection

st.set_page_config(page_title="Cartas — Nacional 2026", page_icon="🏆", layout="wide")
st.header("Cartas")

conn = get_connection()

BASIC_LANDS = ["Forest", "Island", "Mountain", "Plains", "Swamp"]


@st.cache_data(ttl=3600)
def load_type_options():
    return sorted(
        r[0] for r in conn.execute(
            "SELECT DISTINCT card_type FROM cards WHERE card_type IS NOT NULL"
        ).fetchall()
    )


@st.cache_data(ttl=3600)
def load_archetype_options():
    return [r[0] for r in conn.execute(
        "SELECT DISTINCT archetype FROM decks WHERE archetype != 'Unknown' ORDER BY archetype"
    ).fetchall()]


@st.cache_data(ttl=3600)
def load_card_name_options():
    return [r[0] for r in conn.execute(
        "SELECT DISTINCT card_name FROM deck_cards ORDER BY card_name"
    ).fetchall()]


# Filters
st.subheader("Filtros")
fcol1, fcol2, fcol3 = st.columns([2, 2, 2])
with fcol1:
    type_opts = load_type_options()
    sel_types = st.multiselect("Tipo de carta", type_opts, default=type_opts)
with fcol2:
    sel_archetypes = st.multiselect("Arquetipos", load_archetype_options(), default=[])
with fcol3:
    sel_cards = st.multiselect("Carta específica", load_card_name_options(), default=[])

bcol1, bcol2, bcol3 = st.columns([1, 1, 2])
with bcol1:
    include_main = st.toggle("Mainboard", value=True)
with bcol2:
    include_sb = st.toggle("Sideboard", value=False)
with bcol3:
    max_pos = conn.execute("SELECT MAX(position) FROM decks").fetchone()[0] or 108
    top_n = st.slider("Filtrar por posición — hasta la posición:", 1, max_pos, max_pos)

exclude_basics = st.checkbox("Excluir tierras básicas", value=False)


@st.cache_data(ttl=3600)
def load_top_cards(types, archetypes, cards, incl_main, incl_sb, top_n, excl_basics):
    if not incl_main and not incl_sb:
        return pd.DataFrame()

    extra = " AND d.position <= ?"
    params: list = [top_n]

    if incl_main and not incl_sb:
        extra += " AND dc.is_sideboard = 0"
    elif incl_sb and not incl_main:
        extra += " AND dc.is_sideboard = 1"

    if archetypes:
        extra += f" AND d.archetype IN ({','.join(['?']*len(archetypes))})"
        params.extend(archetypes)
    if types:
        extra += f" AND c.card_type IN ({','.join(['?']*len(types))})"
        params.extend(types)
    if cards:
        extra += f" AND dc.card_name IN ({','.join(['?']*len(cards))})"
        params.extend(cards)
    if excl_basics:
        extra += f" AND dc.card_name NOT IN ({','.join(['?']*len(BASIC_LANDS))})"
        params.extend(BASIC_LANDS)

    total_decks = conn.execute("SELECT COUNT(*) FROM decks").fetchone()[0]
    return pd.read_sql_query(
        f"""SELECT dc.card_name, c.card_type,
                  COUNT(DISTINCT dc.deck_id) AS decks,
                  SUM(dc.quantity) AS total_copias,
                  ROUND(AVG(dc.quantity), 2) AS avg_por_mazo,
                  MIN(d.position) AS mejor_pos,
                  ROUND(COUNT(DISTINCT dc.deck_id) * 100.0 / {total_decks}, 1) AS pct_meta
           FROM deck_cards dc
           JOIN decks d ON dc.deck_id = d.id
           LEFT JOIN cards c ON c.name = dc.card_name
           WHERE 1=1{extra}
           GROUP BY dc.card_name
           ORDER BY decks DESC
           LIMIT 100""",
        conn, params=params,
    )


@st.cache_data(ttl=3600)
def load_card_search(query: str, incl_main: bool, incl_sb: bool, top_n: int):
    if not incl_main and not incl_sb:
        return pd.DataFrame()
    board = ""
    if incl_main and not incl_sb:
        board = " AND dc.is_sideboard = 0"
    elif incl_sb and not incl_main:
        board = " AND dc.is_sideboard = 1"
    return pd.read_sql_query(
        f"""SELECT dc.card_name, c.card_type, d.archetype,
                  COUNT(DISTINCT dc.deck_id) AS decks,
                  ROUND(AVG(dc.quantity), 1) AS avg_qty,
                  MIN(d.position) AS mejor_pos,
                  dc.is_sideboard AS sideboard
           FROM deck_cards dc
           JOIN decks d ON dc.deck_id = d.id
           LEFT JOIN cards c ON c.name = dc.card_name
           WHERE dc.card_name LIKE ? AND d.position <= ?{board}
           GROUP BY dc.card_name, d.archetype, dc.is_sideboard
           ORDER BY decks DESC""",
        conn, params=[f"%{query}%", top_n],
    )


st.divider()
st.subheader("Cartas más jugadas")

if not include_main and not include_sb:
    st.info("Activá al menos Mainboard o Sideboard.")
    st.stop()

top_cards = load_top_cards(
    tuple(sorted(sel_types)), tuple(sorted(sel_archetypes)),
    tuple(sorted(sel_cards)), include_main, include_sb, top_n, exclude_basics,
)

if top_cards.empty:
    st.info("Sin resultados con los filtros actuales.")
else:
    st.dataframe(
        top_cards.rename(columns={
            "card_name": "Carta", "card_type": "Tipo", "decks": "Mazos",
            "total_copias": "Copias totales", "avg_por_mazo": "Copias prom.",
            "mejor_pos": "Mejor pos.", "pct_meta": "% del torneo",
        }),
        column_config={
            "% del torneo": st.column_config.ProgressColumn(
                "% del torneo", min_value=0, max_value=100, format="%.1f%%"
            ),
        },
        use_container_width=True, hide_index=True,
    )

    if "card_type" in top_cards.columns and top_cards["card_type"].notna().any():
        type_counts = top_cards.groupby("card_type")["decks"].sum().reset_index()
        fig = px.pie(type_counts, values="decks", names="card_type",
                     title="Distribución por tipo de carta")
        st.plotly_chart(fig, use_container_width=True)

st.divider()
st.subheader("Buscar carta")
query = st.text_input("Nombre de carta (parcial)", placeholder="Lightning Bolt...")
if query:
    results = load_card_search(query, include_main, include_sb, top_n)
    if results.empty:
        st.info("Sin resultados.")
    else:
        st.dataframe(
            results.rename(columns={
                "card_name": "Carta", "card_type": "Tipo", "archetype": "Arquetipo",
                "decks": "Mazos", "avg_qty": "Copias prom.",
                "mejor_pos": "Mejor pos.", "sideboard": "SB",
            }),
            column_config={"SB": st.column_config.CheckboxColumn("SB", disabled=True)},
            use_container_width=True, hide_index=True,
        )
