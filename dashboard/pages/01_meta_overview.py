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
from components.charts import meta_pie, meta_bar, position_box

st.set_page_config(page_title="Meta Overview — Nacional 2026", layout="wide")
st.header("Meta Overview")
st.caption("Distribución de arquetipos y rendimiento en el Nacional Argentino de Premodern 2026.")

conn = get_connection()


@st.cache_data(ttl=3600)
def load_meta():
    return pd.read_sql_query(
        """SELECT archetype, deck_count, meta_share_pct, avg_position, top8_count, top16_count
           FROM meta_summary_cache
           ORDER BY deck_count DESC""",
        conn,
    )


@st.cache_data(ttl=3600)
def load_positions():
    return pd.read_sql_query(
        """SELECT d.archetype, d.position, d.player_name
           FROM decks d
           WHERE d.archetype != 'Unknown' AND d.position IS NOT NULL""",
        conn,
    )


meta = load_meta()
positions = load_positions()

if meta.empty:
    st.warning("No hay datos de meta. Ejecuta `python ingest/build_db.py` primero.")
    st.stop()

# KPIs rápidos
top_arch = meta.iloc[0]["archetype"] if not meta.empty else "—"
top_share = meta.iloc[0]["meta_share_pct"] if not meta.empty else 0
n_top8_archs = meta[meta["top8_count"] > 0]["archetype"].nunique()

col1, col2, col3 = st.columns(3)
col1.metric("Arquetipo más jugado", top_arch, f"{top_share:.1f}% del meta")
col2.metric("Arquetipos en Top 8", n_top8_archs)
col3.metric("Arquetipos distintos", len(meta))

st.divider()

# Tier table
st.subheader("Tabla de arquetipos")

display_meta = meta.rename(columns={
    "archetype": "Arquetipo",
    "deck_count": "Mazos",
    "meta_share_pct": "% Meta",
    "avg_position": "Pos. promedio",
    "top8_count": "Top 8",
    "top16_count": "Top 16",
})
st.dataframe(
    display_meta,
    use_container_width=True,
    hide_index=True,
    column_config={
        "% Meta": st.column_config.ProgressColumn("% Meta", min_value=0, max_value=100, format="%.1f%%"),
    },
)

st.divider()

# Charts
col1, col2 = st.columns(2)
with col1:
    st.plotly_chart(meta_pie(meta), use_container_width=True)
with col2:
    st.plotly_chart(meta_bar(meta), use_container_width=True)

# Position distribution
if not positions.empty:
    st.subheader("Distribución de posiciones por arquetipo")
    min_decks = st.slider("Mínimo de mazos para mostrar arquetipo", 1, 5, 3)
    fig = position_box(positions, min_decks=min_decks)
    st.plotly_chart(fig, use_container_width=True)

# Top 8 breakdown
st.subheader("Top 8")
top8 = pd.read_sql_query(
    """SELECT d.position AS Pos, d.player_name AS Jugador, d.archetype AS Arquetipo,
              d.swiss_points AS Pts, d.pct_vpo AS '%VPO', d.pct_jg AS '%JG'
       FROM decks d
       WHERE d.position <= 8
       ORDER BY d.position""",
    conn,
)
if not top8.empty:
    top8["Jugador"] = top8["Jugador"].str.title()
    st.dataframe(top8, use_container_width=True, hide_index=True)
else:
    st.info("No hay datos de top 8 (posiciones no cargadas).")

# Scatter: % Meta vs Posición promedio
if len(meta) >= 3:
    st.subheader("Popularidad vs Rendimiento")
    fig_scatter = px.scatter(
        meta[meta["avg_position"].notna()],
        x="meta_share_pct", y="avg_position",
        size="deck_count",
        color="archetype",
        hover_name="archetype",
        hover_data={"deck_count": True, "top8_count": True, "avg_position": ":.1f"},
        title="% Meta vs Posición promedio",
        labels={"meta_share_pct": "% del Meta", "avg_position": "Posición promedio",
                "deck_count": "Mazos", "archetype": "Arquetipo"},
    )
    fig_scatter.update_yaxes(autorange="reversed", title="Posición promedio (menor = mejor)")
    fig_scatter.update_layout(showlegend=False)
    st.plotly_chart(fig_scatter, use_container_width=True)
