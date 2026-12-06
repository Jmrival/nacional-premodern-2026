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

st.set_page_config(page_title="Explorador de Mazos — Nacional 2026", layout="wide")
set_lang()
st.header(t("deck_explorer_title"))

conn = get_connection()


@st.cache_data(ttl=3600)
def load_decks():
    return pd.read_sql_query(
        """SELECT d.id AS deck_id, d.position, d.player_name, d.archetype,
                  d.swiss_points,
                  CASE WHEN dc.deck_id IS NOT NULL THEN 1 ELSE 0 END AS tiene_lista
           FROM decks d
           LEFT JOIN (SELECT DISTINCT deck_id FROM deck_cards) dc ON dc.deck_id = d.id
           ORDER BY COALESCE(d.position, 9999)""",
        conn,
    )


@st.cache_data(ttl=3600)
def load_decklist(deck_id: int):
    return pd.read_sql_query(
        """SELECT dc.card_name, dc.quantity, dc.is_sideboard, c.card_type
           FROM deck_cards dc
           LEFT JOIN cards c ON c.name = dc.card_name
           WHERE dc.deck_id = ?
           ORDER BY dc.is_sideboard, c.card_type, dc.card_name""",
        conn, params=[deck_id],
    )


decks = load_decks()
all_label = t("all")
archetypes = [all_label] + sorted(decks["archetype"].unique().tolist())

col1, col2, col3 = st.columns([2, 2, 1])
with col1:
    search = st.text_input(t("search_player"), placeholder=t("player_name_ph"))
with col2:
    arch_filter = st.selectbox(t("archetype"), archetypes)
with col3:
    only_with_list = st.checkbox(t("only_with_list"), value=False)

filtered = decks.copy()
if search:
    filtered = filtered[filtered["player_name"].str.contains(search, case=False, na=False)]
if arch_filter != all_label:
    filtered = filtered[filtered["archetype"] == arch_filter]
if only_with_list:
    filtered = filtered[filtered["tiene_lista"] == 1]

st.caption(f"{len(filtered)} {t('decks_found')}")

display_filtered = filtered.copy()
display_filtered["player_name"] = display_filtered["player_name"].str.title()
list_col = t("has_list")
event = st.dataframe(
    display_filtered[["position", "player_name", "archetype", "swiss_points", "tiene_lista"]].rename(columns={
        "position": t("position"), "player_name": t("player"), "archetype": t("archetype"),
        "swiss_points": t("points"), "tiene_lista": list_col,
    }),
    use_container_width=True,
    hide_index=True,
    column_config={
        list_col: st.column_config.CheckboxColumn(list_col, disabled=True),
    },
    on_select="rerun",
    selection_mode="single-row",
)

selected_rows = event.selection.rows if event and event.selection else []

if selected_rows:
    row = filtered.iloc[selected_rows[0]]
    pos_label = f"#{int(row['position'])}" if pd.notna(row["position"]) else "Sin pos."
    st.subheader(f"{pos_label} — {str(row['player_name']).title()} · {row['archetype']}")

    if not row["tiene_lista"]:
        st.info(t("no_list"))
    else:
        decklist = load_decklist(int(row["deck_id"]))
        main = decklist[decklist["is_sideboard"] == 0]
        side = decklist[decklist["is_sideboard"] == 1]

        def _height(n: int) -> int:
            return max(n * 35 + 38 + 3, 100)

        col1, col2 = st.columns(2)
        with col1:
            st.markdown(f"**{t('mainboard')} ({int(main['quantity'].sum())} {t('cards')})**")
            st.dataframe(
                main[["card_name", "quantity", "card_type"]].rename(columns={
                    "card_name": t("card_name"), "quantity": "Q", "card_type": t("type"),
                }),
                use_container_width=True, hide_index=True, height=_height(len(main)),
            )
        with col2:
            st.markdown(f"**{t('sideboard')} ({int(side['quantity'].sum())} {t('cards')})**")
            if side.empty:
                st.info(f"{'Sin sideboard.' if st.session_state.get('lang','es')=='es' else 'No sideboard.'}")
            else:
                st.dataframe(
                    side[["card_name", "quantity", "card_type"]].rename(columns={
                        "card_name": t("card_name"), "quantity": "Q", "card_type": t("type"),
                    }),
                    use_container_width=True, hide_index=True, height=_height(len(side)),
                )

        with st.expander(t("export_text")):
            lines = []
            by_type: dict = {}
            for _, r in main.iterrows():
                ct = r["card_type"] or "Other"
                by_type.setdefault(ct, []).append(f"{int(r['quantity'])} {r['card_name']}")
            for ct, cards in sorted(by_type.items()):
                lines.append(f"// {ct}")
                lines.extend(cards)
            if not side.empty:
                lines.append("")
                lines.append(f"// {t('sideboard')}")
                for _, r in side.iterrows():
                    lines.append(f"{int(r['quantity'])} {r['card_name']}")
            st.code("\n".join(lines), language="text")
else:
    st.info(f"{'Selecciona un mazo de la tabla para ver su lista completa.' if st.session_state.get('lang','es')=='es' else 'Select a deck from the table to view its full list.'}")
