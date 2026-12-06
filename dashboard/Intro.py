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

st.set_page_config(
    page_title="Nacional Argentino de Premodern 2026",
    page_icon="🏆",
    layout="wide",
)

conn = get_connection()

st.title("🏆 Nacional Argentino de Premodern 2026")
st.caption("Buenos Aires · 21 de noviembre de 2026 · Magic Lair")

n_players = conn.execute("SELECT COUNT(*) FROM decks").fetchone()[0]
n_archetypes = conn.execute("SELECT COUNT(DISTINCT archetype) FROM decks WHERE archetype != 'Unknown'").fetchone()[0]
n_with_lists = conn.execute(
    "SELECT COUNT(DISTINCT deck_id) FROM deck_cards"
).fetchone()[0]

col1, col2, col3 = st.columns(3)
col1.metric("Jugadores", n_players)
col2.metric("Arquetipos distintos", n_archetypes)
col3.metric("Mazos con lista", n_with_lists)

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
    st.subheader("Arquetipos: Popularidad vs Éxito")
    plot_df = arch_df[arch_df["mejor_pos"].notna()].copy()
    # Solo mostrar etiqueta de texto para arquetipos con 3+ mazos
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
            "mazos": "Mazos en el torneo",
            "mejor_pos": "Mejor posición alcanzada",
            "pos_promedio": "Pos. promedio",
            "top8": "Top 8",
            "top16": "Top 16",
        },
        size_max=45,
        color="mazos",
        color_continuous_scale="RdBu_r",
    )
    fig.update_yaxes(autorange="reversed", title="Mejor posición (↑ = mejor)")
    fig.update_xaxes(title="Mazos jugados (popularidad)")
    fig.update_traces(textposition="top center", textfont_size=10)
    fig.update_layout(
        showlegend=False,
        coloraxis_showscale=False,
        height=440,
        margin=dict(t=10, b=10),
    )
    st.plotly_chart(fig, use_container_width=True)
    st.caption("Eje Y invertido: más arriba = mejor resultado. Tamaño de burbuja proporcional a la cantidad de mazos.")

st.divider()

st.subheader("Ranking final")
show_all = st.toggle("Ver todos los jugadores", value=False)
rankings = load_rankings()
table_source = rankings if show_all else rankings.head(16)

display = table_source.copy()
display["jugador"] = display["jugador"].str.title()
display = display.rename(columns={
    "ranking": "Pos.", "jugador": "Jugador", "mazo": "Arquetipo",
    "puntos": "Pts", "pct_vpo": "%VPO", "pct_jg": "%JG", "pct_jgo": "%JGO",
})

st.caption("Haz clic en una fila para ver el mazo completo.")
event = st.dataframe(
    display[["Pos.", "Jugador", "Arquetipo", "Pts", "%VPO", "%JG", "%JGO"]],
    use_container_width=True,
    hide_index=True,
    on_select="rerun",
    selection_mode="single-row",
)

selected_rows = event.selection.rows if event and event.selection else []

if selected_rows:
    row = table_source.iloc[selected_rows[0]]
    pos_label = f"#{int(row['ranking'])}" if pd.notna(row["ranking"]) else "Sin posición"
    st.subheader(f"{pos_label} — {str(row['jugador']).title()} ({row['mazo']})")

    if not row["tiene_lista"]:
        st.info("No hay lista disponible para este jugador.")
    else:
        decklist = load_decklist(int(row["deck_id"]))
        main = decklist[decklist["is_sideboard"] == 0]
        side = decklist[decklist["is_sideboard"] == 1]

        def _height(n: int) -> int:
            return n * 35 + 38 + 3

        col1, col2 = st.columns(2)
        with col1:
            main_total = int(main["quantity"].sum())
            st.markdown(f"**Mainboard ({main_total} cartas)**")
            st.dataframe(
                main[["card_name", "quantity", "card_type"]].rename(columns={
                    "card_name": "Carta", "quantity": "Q", "card_type": "Tipo",
                }),
                use_container_width=True, hide_index=True, height=_height(len(main)),
            )
        with col2:
            side_total = int(side["quantity"].sum())
            st.markdown(f"**Sideboard ({side_total} cartas)**")
            if side.empty:
                st.info("Sin sideboard registrado.")
            else:
                st.dataframe(
                    side[["card_name", "quantity", "card_type"]].rename(columns={
                        "card_name": "Carta", "quantity": "Q", "card_type": "Tipo",
                    }),
                    use_container_width=True, hide_index=True, height=_height(len(side)),
                )
else:
    st.info("Selecciona una fila del ranking para ver el mazo.")
