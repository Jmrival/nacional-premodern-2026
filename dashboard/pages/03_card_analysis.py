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
from i18n import set_lang, t

st.set_page_config(page_title="Análisis de Cartas — Nacional 2026", layout="wide")
set_lang()
st.header(t("card_analysis_title"))

conn = get_connection()
is_es = st.session_state.get("lang", "es") == "es"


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

tab1, tab2 = st.tabs([t("top_cards"), t("by_archetype")])

with tab1:
    board_opt = st.radio(f"{'Zona' if is_es else 'Zone'}", [t("mainboard"), t("sideboard")], horizontal=True)
    is_sb = board_opt == t("sideboard")
    top_n = st.slider(t("top_n_cards"), 10, 50, 25, key="global_top_n")

    df = load_top_cards(is_sideboard=is_sb)
    if df.empty:
        st.info(f"{'No hay datos de cartas.' if is_es else 'No card data available.'}")
    else:
        st.plotly_chart(top_cards_bar(df.head(top_n)), use_container_width=True)

        st.subheader(f"{'Tabla completa' if is_es else 'Full table'}")
        pct_col = "% Mazos" if is_es else "% Decks"
        display = df.head(top_n).rename(columns={
            "card_name": t("card_name"), "card_type": t("type"),
            "decks_with_card": t("decks_col"), "pct_decks": pct_col,
            "avg_copies": t("avg_copies"),
        })
        st.dataframe(display, use_container_width=True, hide_index=True,
                     column_config={
                         pct_col: st.column_config.ProgressColumn(
                             pct_col, min_value=0, max_value=100, format="%.1f%%"),
                     })

with tab2:
    arch_sel = st.selectbox(t("archetype"), archetypes)
    board_opt2 = st.radio(f"{'Zona' if is_es else 'Zone'}", [t("mainboard"), t("sideboard")], horizontal=True, key="arch_board")
    is_sb2 = board_opt2 == t("sideboard")
    top_n2 = st.slider(t("top_n_cards"), 10, 50, 20, key="arch_top_n")

    df2 = load_top_cards(is_sideboard=is_sb2, archetype=arch_sel)
    if df2.empty:
        st.info(f"{'No hay datos para' if is_es else 'No data for'} {arch_sel}.")
    else:
        st.plotly_chart(
            px.bar(
                df2.head(top_n2).sort_values("decks_with_card"),
                x="decks_with_card", y="card_name", orientation="h",
                title=f"{'Cartas más jugadas en' if is_es else 'Most played cards in'} {arch_sel} — {board_opt2}",
                labels={"decks_with_card": t("decks_col"), "card_name": t("card_name")},
                color="avg_copies", color_continuous_scale="YlOrRd",
                text="decks_with_card",
            ).update_traces(textposition="outside")
            .update_layout(coloraxis_colorbar_title=f"{'Copias' if is_es else 'Copies'}<br>{'prom.' if is_es else 'avg.'}", yaxis_title=""),
            use_container_width=True,
        )

        display2 = df2.head(top_n2).rename(columns={
            "card_name": t("card_name"), "card_type": t("type"),
            "decks_with_card": t("decks_col"), "pct_decks": "% Mazos" if is_es else "% Decks",
            "avg_copies": t("avg_copies"),
        })
        st.dataframe(display2, use_container_width=True, hide_index=True)
