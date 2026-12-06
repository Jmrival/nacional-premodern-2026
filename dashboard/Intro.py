import sys
from pathlib import Path

import pandas as pd
import plotly.express as px
import streamlit as st

_ROOT = Path(__file__).resolve().parent.parent
_DASH = Path(__file__).resolve().parent
sys.path.insert(0, str(_ROOT))
sys.path.insert(0, str(_DASH))

from nacional_db import get_connection
from i18n import set_lang, t

st.set_page_config(
    page_title="Nacional Argentino de Premodern 2026",
    page_icon="🏆",
    layout="wide",
)

set_lang()
conn = get_connection()

st.title("🏆 Nacional Argentino de Premodern 2026")
st.caption(t("intro_subtitle"))

n_players = conn.execute("SELECT COUNT(*) FROM decks").fetchone()[0]
n_archetypes = conn.execute("SELECT COUNT(DISTINCT archetype) FROM decks WHERE archetype != 'Unknown'").fetchone()[0]
n_with_lists = conn.execute(
    "SELECT COUNT(DISTINCT deck_id) FROM deck_cards"
).fetchone()[0]

col1, col2, col3 = st.columns(3)
col1.metric(t("players"), n_players)
col2.metric(t("distinct_archetypes"), n_archetypes)
col3.metric(t("decks_with_list"), n_with_lists)

st.divider()


@st.cache_data(ttl=3600)
def load_rankings():
    return pd.read_sql_query(
        """SELECT d.id AS deck_id, d.position AS ranking, d.player_name AS jugador,
                  d.archetype AS mazo, d.swiss_points AS puntos,
                  d.pct_vpo, d.pct_jg, d.pct_jgo,
                  CASE WHEN dc.deck_id IS NOT NULL THEN 1 ELSE 0 END AS tiene_lista
           FROM decks d
           LEFT JOIN (SELECT DISTINCT deck_id FROM deck_cards) dc ON dc.deck_id = d.id
           ORDER BY COALESCE(d.position, 9999), d.swiss_points DESC""",
        conn,
    )


@st.cache_data(ttl=3600)
def load_decklist(deck_id: int):
    return pd.read_sql_query(
        """SELECT dc.card_name, dc.quantity, dc.is_sideboard,
                  c.card_type
           FROM deck_cards dc
           LEFT JOIN cards c ON c.name = dc.card_name
           WHERE dc.deck_id = ?
           ORDER BY dc.is_sideboard, c.card_type, dc.card_name""",
        conn, params=[deck_id],
    )


@st.cache_data(ttl=3600)
def load_archetype_summary():
    return pd.read_sql_query(
        """SELECT archetype,
                  COUNT(*) AS mazos,
                  MIN(CASE WHEN position IS NOT NULL THEN position END) AS mejor_pos,
                  ROUND(AVG(CASE WHEN position IS NOT NULL THEN position END), 1) AS pos_promedio,
                  SUM(CASE WHEN position <= 8 THEN 1 ELSE 0 END) AS top8,
                  SUM(CASE WHEN position <= 16 THEN 1 ELSE 0 END) AS top16
           FROM decks
           WHERE archetype != 'Unknown'
           GROUP BY archetype
           HAVING COUNT(*) >= 2
           ORDER BY mazos DESC""",
        conn,
    )


arch_df = load_archetype_summary()
if not arch_df.empty and arch_df["mejor_pos"].notna().any():
    st.subheader(t("pop_vs_success"))
    plot_df = arch_df[arch_df["mejor_pos"].notna()].copy()
    plot_df["label"] = plot_df.apply(
        lambda r: r["archetype"] if r["mazos"] >= 3 else "", axis=1
    )
    fig = px.scatter(
        plot_df,
        x="mazos",
        y="mejor_pos",
        size="mazos",
        text="label",
        hover_name="archetype",
        hover_data={
            "archetype": False,
            "mazos": True,
            "mejor_pos": True,
            "pos_promedio": True,
            "top8": True,
            "top16": True,
        },
        labels={
            "mazos": t("decks_played"),
            "mejor_pos": t("best_pos_reached"),
            "pos_promedio": t("avg_pos"),
            "top8": "Top 8",
            "top16": "Top 16",
        },
        size_max=45,
        color="mazos",
        color_continuous_scale="RdBu_r",
    )
    fig.update_yaxes(autorange="reversed", title=t("pos_up_better"))
    fig.update_xaxes(title=t("decks_played"))
    fig.update_traces(textposition="top center", textfont_size=10)
    fig.update_layout(
        showlegend=False,
        coloraxis_showscale=False,
        height=440,
        margin=dict(t=10, b=10),
    )
    st.plotly_chart(fig, use_container_width=True)
    st.caption(t("bubble_caption"))

st.divider()

st.subheader(t("final_ranking"))
show_all = st.toggle(t("see_all_players"), value=False)
rankings = load_rankings()
table_source = rankings if show_all else rankings.head(16)

display = table_source.copy()
display["jugador"] = display["jugador"].str.title()
display = display.rename(columns={
    "ranking": t("position"), "jugador": t("player"), "mazo": t("archetype"),
    "puntos": t("points"), "pct_vpo": "%VPO", "pct_jg": "%JG", "pct_jgo": "%JGO",
})

pos_col = t("position")
player_col = t("player")
arch_col = t("archetype")
pts_col = t("points")

st.caption(t("click_row"))
event = st.dataframe(
    display[[pos_col, player_col, arch_col, pts_col, "%VPO", "%JG", "%JGO"]],
    use_container_width=True,
    hide_index=True,
    on_select="rerun",
    selection_mode="single-row",
)

selected_rows = event.selection.rows if event and event.selection else []

if selected_rows:
    row = table_source.iloc[selected_rows[0]]
    pos_label = f"#{int(row['ranking'])}" if pd.notna(row["ranking"]) else t("no_position")
    st.subheader(f"{pos_label} — {str(row['jugador']).title()} ({row['mazo']})")

    if not row["tiene_lista"]:
        st.info(t("no_list"))
    else:
        decklist = load_decklist(int(row["deck_id"]))
        main = decklist[decklist["is_sideboard"] == 0]
        side = decklist[decklist["is_sideboard"] == 1]

        def _height(n: int) -> int:
            return n * 35 + 38 + 3

        col1, col2 = st.columns(2)
        with col1:
            main_total = int(main["quantity"].sum())
            st.markdown(f"**{t('mainboard')} ({main_total} {t('cards')})**")
            st.dataframe(
                main[["card_name", "quantity", "card_type"]].rename(columns={
                    "card_name": t("card_name"), "quantity": "Q", "card_type": t("type"),
                }),
                use_container_width=True, hide_index=True, height=_height(len(main)),
            )
        with col2:
            side_total = int(side["quantity"].sum())
            st.markdown(f"**{t('sideboard')} ({side_total} {t('cards')})**")
            if side.empty:
                st.info(f"{'Sin sideboard registrado.' if st.session_state.get('lang','es')=='es' else 'No sideboard registered.'}")
            else:
                st.dataframe(
                    side[["card_name", "quantity", "card_type"]].rename(columns={
                        "card_name": t("card_name"), "quantity": "Q", "card_type": t("type"),
                    }),
                    use_container_width=True, hide_index=True, height=_height(len(side)),
                )
else:
    st.info(f"{'Selecciona una fila del ranking para ver el mazo.' if st.session_state.get('lang','es')=='es' else 'Select a row from the ranking to view the deck.'}")
