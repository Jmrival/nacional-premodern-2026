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
from components.charts import top_cards_bar

st.set_page_config(page_title="Análisis de Cartas — Nacional 2026", layout="wide")
st.header("Análisis de Cartas")

conn = get_connection()


@st.cache_data(ttl=3600)
def load_top_cards(is_sideboard: bool = False, archetype: str | None = None):
    arch_filter = "AND d.archetype = ?" if archetype else ""
    params = [int(is_sideboard)]
    if archetype:
        params.append(archetype)
    total_decks_q = "SELECT COUNT(*) FROM decks" + (" WHERE archetype = ?" if archetype else "")
    total_params = [archetype] if archetype else []
    total = conn.execute(total_decks_q, total_params).fetchone()[0]
    if total == 0:
        return pd.DataFrame()
    return pd.read_sql_query(
        f"""SELECT dc.card_name, c.card_type,
                   COUNT(DISTINCT dc.deck_id) AS decks_with_card,
                   ROUND(COUNT(DISTINCT dc.deck_id) * 100.0 / {total}, 1) AS pct_decks,
                   ROUND(AVG(dc.quantity), 2) AS avg_copies
            FROM deck_cards dc
            LEFT JOIN cards c ON c.name = dc.card_name
            JOIN decks d ON d.id = dc.deck_id
            WHERE dc.is_sideboard = ? {arch_filter}
            GROUP BY dc.card_name
            ORDER BY decks_with_card DESC""",
        conn, params=params,
    )


@st.cache_data(ttl=3600)
def load_archetypes():
    return [r[0] for r in conn.execute(
        "SELECT DISTINCT archetype FROM decks WHERE archetype != 'Unknown' ORDER BY archetype"
    ).fetchall()]


archetypes = load_archetypes()

tab1, tab2 = st.tabs(["Cartas más jugadas", "Por arquetipo"])

with tab1:
    board_opt = st.radio("Zona", ["Mainboard", "Sideboard"], horizontal=True)
    is_sb = board_opt == "Sideboard"
    top_n = st.slider("Top N cartas", 10, 50, 25, key="global_top_n")

    df = load_top_cards(is_sideboard=is_sb)
    if df.empty:
        st.info("No hay datos de cartas.")
    else:
        st.plotly_chart(top_cards_bar(df.head(top_n)), use_container_width=True)

        st.subheader("Tabla completa")
        display = df.head(top_n).rename(columns={
            "card_name": "Carta", "card_type": "Tipo",
            "decks_with_card": "Mazos", "pct_decks": "% Mazos",
            "avg_copies": "Copias prom.",
        })
        st.dataframe(display, use_container_width=True, hide_index=True,
                     column_config={
                         "% Mazos": st.column_config.ProgressColumn(
                             "% Mazos", min_value=0, max_value=100, format="%.1f%%"),
                     })

with tab2:
    arch_sel = st.selectbox("Arquetipo", archetypes)
    board_opt2 = st.radio("Zona", ["Mainboard", "Sideboard"], horizontal=True, key="arch_board")
    is_sb2 = board_opt2 == "Sideboard"
    top_n2 = st.slider("Top N cartas", 10, 50, 20, key="arch_top_n")

    df2 = load_top_cards(is_sideboard=is_sb2, archetype=arch_sel)
    if df2.empty:
        st.info(f"No hay datos para {arch_sel}.")
    else:
        st.plotly_chart(
            px.bar(
                df2.head(top_n2).sort_values("decks_with_card"),
                x="decks_with_card", y="card_name", orientation="h",
                title=f"Cartas más jugadas en {arch_sel} — {board_opt2}",
                labels={"decks_with_card": "Mazos", "card_name": "Carta"},
                color="avg_copies", color_continuous_scale="YlOrRd",
                text="decks_with_card",
            ).update_traces(textposition="outside")
            .update_layout(coloraxis_colorbar_title="Copias<br>prom.", yaxis_title=""),
            use_container_width=True,
        )

        display2 = df2.head(top_n2).rename(columns={
            "card_name": "Carta", "card_type": "Tipo",
            "decks_with_card": "Mazos", "pct_decks": "% Mazos",
            "avg_copies": "Copias prom.",
        })
        st.dataframe(display2, use_container_width=True, hide_index=True)
