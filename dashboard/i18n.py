import streamlit as st

TRANSLATIONS = {
    # --- Global ---
    "lang_label":          {"es": "Idioma", "en": "Language"},
    "decks":               {"es": "Mazos", "en": "Decks"},
    "players":             {"es": "Jugadores", "en": "Players"},
    "archetype":           {"es": "Arquetipo", "en": "Archetype"},
    "archetypes":          {"es": "Arquetipos", "en": "Archetypes"},
    "cards":               {"es": "Cartas", "en": "Cards"},
    "position":            {"es": "Pos.", "en": "Pos."},
    "player":              {"es": "Jugador", "en": "Player"},
    "points":              {"es": "Pts", "en": "Pts"},
    "type":                {"es": "Tipo", "en": "Type"},
    "best_pos":            {"es": "Mejor pos.", "en": "Best pos."},
    "avg_copies":          {"es": "Copias prom.", "en": "Avg. copies"},
    "pct_archetype":       {"es": "% del arquetipo", "en": "% of archetype"},
    "pct_meta":            {"es": "% del torneo", "en": "% of field"},
    "mainboard":           {"es": "Mainboard", "en": "Mainboard"},
    "sideboard":           {"es": "Sideboard", "en": "Sideboard"},
    "no_list":             {"es": "No hay lista disponible para este jugador.", "en": "No decklist available for this player."},
    "top8":                {"es": "Top 8", "en": "Top 8"},
    "top16":               {"es": "Top 16", "en": "Top 16"},

    # --- Intro ---
    "intro_subtitle":      {"es": "Buenos Aires · 21 de noviembre de 2026 · Magic Lair",
                            "en": "Buenos Aires · November 21, 2026 · Magic Lair"},
    "distinct_archetypes": {"es": "Arquetipos distintos", "en": "Distinct archetypes"},
    "decks_with_list":     {"es": "Mazos con lista", "en": "Decks with list"},
    "pop_vs_success":      {"es": "Arquetipos: Popularidad vs Éxito", "en": "Archetypes: Popularity vs Success"},
    "decks_played":        {"es": "Mazos jugados (popularidad)", "en": "Decks played (popularity)"},
    "best_pos_reached":    {"es": "Mejor posición alcanzada", "en": "Best position reached"},
    "pos_up_better":       {"es": "Mejor posición (↑ = mejor)", "en": "Best position (↑ = better)"},
    "bubble_caption":      {"es": "Eje Y invertido: más arriba = mejor resultado. Tamaño de burbuja proporcional a la cantidad de mazos.",
                            "en": "Y axis inverted: higher = better result. Bubble size proportional to number of decks."},
    "final_ranking":       {"es": "Ranking final", "en": "Final ranking"},
    "see_all_players":     {"es": "Ver todos los jugadores", "en": "Show all players"},
    "click_row":           {"es": "Haz clic en una fila para ver el mazo completo.", "en": "Click a row to see the full decklist."},
    "no_position":         {"es": "Sin posición", "en": "No position"},
    "avg_pos":             {"es": "Pos. promedio", "en": "Avg. position"},
    "best_position":       {"es": "Mejor posición", "en": "Best position"},

    # --- Meta Overview ---
    "meta_title":          {"es": "Meta Overview", "en": "Meta Overview"},
    "meta_share":          {"es": "Meta Share %", "en": "Meta Share %"},
    "avg_position":        {"es": "Posición promedio", "en": "Avg. position"},
    "meta_distribution":   {"es": "Distribución del meta", "en": "Meta distribution"},
    "archetypes_by_count": {"es": "Arquetipos por cantidad de mazos", "en": "Archetypes by deck count"},
    "position_dist":       {"es": "Distribución de posiciones por arquetipo", "en": "Position distribution by archetype"},
    "meta_vs_position":    {"es": "% Meta vs posición promedio", "en": "Meta % vs avg position"},
    "top8_section":        {"es": "Top 8", "en": "Top 8"},

    # --- Deck Explorer ---
    "deck_explorer_title": {"es": "Explorador de Mazos", "en": "Deck Explorer"},
    "search_player":       {"es": "Buscar jugador", "en": "Search player"},
    "player_name_ph":      {"es": "Nombre del jugador...", "en": "Player name..."},
    "all":                 {"es": "Todos", "en": "All"},
    "only_with_list":      {"es": "Solo con lista", "en": "Only with list"},
    "decks_found":         {"es": "mazos encontrados", "en": "decks found"},
    "has_list":            {"es": "Lista", "en": "List"},
    "export_text":         {"es": "Exportar como texto", "en": "Export as text"},

    # --- Card Analysis ---
    "card_analysis_title": {"es": "Análisis de Cartas", "en": "Card Analysis"},
    "top_cards":           {"es": "Cartas más jugadas", "en": "Most played cards"},
    "by_archetype":        {"es": "Por arquetipo", "en": "By archetype"},
    "top_n_cards":         {"es": "Mostrar top N cartas", "en": "Show top N cards"},
    "card_name":           {"es": "Carta", "en": "Card"},
    "decks_col":           {"es": "Mazos", "en": "Decks"},

    # --- Arquetipos ---
    "archetypes_title":    {"es": "Arquetipos", "en": "Archetypes"},
    "core_cards":          {"es": "Cartas centrales — en más del 75% de los mazos", "en": "Core cards — in more than 75% of decks"},
    "flex_slots":          {"es": "Slots flex — entre el 25% y 75% de los mazos", "en": "Flex slots — in 25% to 75% of decks"},
    "sb_common":           {"es": "Sideboard más común", "en": "Most common sideboard"},
    "all_decks_arch":      {"es": "Todos los mazos de", "en": "All decks for"},
    "no_lists_arch":       {"es": "No hay listas disponibles para este arquetipo.", "en": "No decklists available for this archetype."},
    "no_core":             {"es": "Ninguna carta supera el 75% de inclusión.", "en": "No card exceeds 75% inclusion."},
    "no_flex":             {"es": "No hay cartas en este rango.", "en": "No cards in this range."},
    "no_sb":               {"es": "Sin datos de sideboard.", "en": "No sideboard data."},

    # --- Cartas ---
    "cartas_title":        {"es": "Cartas", "en": "Cards"},
    "filters":             {"es": "Filtros", "en": "Filters"},
    "card_type_filter":    {"es": "Tipo de carta", "en": "Card type"},
    "specific_card":       {"es": "Carta específica", "en": "Specific card"},
    "pos_filter":          {"es": "Filtrar por posición — hasta la posición:", "en": "Filter by position — up to position:"},
    "exclude_basics":      {"es": "Excluir tierras básicas", "en": "Exclude basic lands"},
    "top_cards_title":     {"es": "Cartas más jugadas", "en": "Most played cards"},
    "no_results":          {"es": "Sin resultados con los filtros actuales.", "en": "No results with current filters."},
    "activate_toggle":     {"es": "Activá al menos Mainboard o Sideboard.", "en": "Enable at least Mainboard or Sideboard."},
    "type_distribution":   {"es": "Distribución por tipo de carta", "en": "Card type distribution"},
    "search_card":         {"es": "Buscar carta", "en": "Search card"},
    "card_name_ph":        {"es": "Lightning Bolt...", "en": "Lightning Bolt..."},
    "total_copies":        {"es": "Copias totales", "en": "Total copies"},
    "sb_col":              {"es": "SB", "en": "SB"},
}


def set_lang() -> None:
    """Renderiza el selector de idioma en el sidebar y guarda en session_state."""
    if "lang" not in st.session_state:
        st.session_state.lang = "es"
    st.sidebar.selectbox(
        "🌐",
        options=["es", "en"],
        format_func=lambda l: "Español" if l == "es" else "English",
        key="lang",
    )


def t(key: str) -> str:
    lang = st.session_state.get("lang", "es")
    entry = TRANSLATIONS.get(key)
    if entry is None:
        return key
    return entry.get(lang, entry.get("es", key))
