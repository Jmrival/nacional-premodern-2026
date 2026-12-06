import plotly.express as px
import plotly.graph_objects as go
import pandas as pd


def meta_pie(df: pd.DataFrame, top_n: int = 12) -> go.Figure:
    """Pie chart de distribución de arquetipos."""
    top = df.nlargest(top_n, "deck_count").copy()
    others = df.iloc[top_n:]["deck_count"].sum() if len(df) > top_n else 0
    if others > 0:
        top = pd.concat([top, pd.DataFrame([{"archetype": "Otros", "deck_count": others,
                                              "meta_share_pct": round(others * 100 / df["deck_count"].sum(), 1)}])],
                        ignore_index=True)
    fig = px.pie(
        top, values="meta_share_pct", names="archetype",
        title="Distribución del Meta — Nacional Argentino 2026",
        color_discrete_sequence=px.colors.qualitative.Set3,
    )
    fig.update_traces(textposition="inside", textinfo="percent+label")
    fig.update_layout(showlegend=True, legend_title="Arquetipo")
    return fig


def meta_bar(df: pd.DataFrame, top_n: int = 15) -> go.Figure:
    """Bar chart horizontal de arquetipos por cantidad de mazos."""
    top = df.nlargest(top_n, "deck_count").sort_values("deck_count")
    fig = px.bar(
        top, x="deck_count", y="archetype", orientation="h",
        title=f"Arquetipos más jugados — Top {top_n}",
        labels={"deck_count": "Mazos", "archetype": "Arquetipo"},
        color="deck_count",
        color_continuous_scale="Blues",
        text="deck_count",
    )
    fig.update_traces(textposition="outside")
    fig.update_layout(coloraxis_showscale=False, yaxis_title="")
    return fig


def position_box(df: pd.DataFrame, min_decks: int = 3) -> go.Figure:
    """Box plot de posiciones finales por arquetipo."""
    counts = df.groupby("archetype")["position"].count()
    valid = counts[counts >= min_decks].index
    filtered = df[df["archetype"].isin(valid)].copy()
    order = filtered.groupby("archetype")["position"].median().sort_values().index.tolist()
    fig = px.box(
        filtered, x="archetype", y="position",
        category_orders={"archetype": order},
        title="Distribución de posiciones por arquetipo",
        labels={"archetype": "Arquetipo", "position": "Posición final"},
        color="archetype",
        color_discrete_sequence=px.colors.qualitative.Pastel,
    )
    fig.update_layout(showlegend=False, xaxis_tickangle=-35)
    fig.update_yaxes(autorange="reversed")
    return fig


def top_cards_bar(df: pd.DataFrame, top_n: int = 25) -> go.Figure:
    """Bar chart de cartas más jugadas (mainboard)."""
    top = df.nlargest(top_n, "decks_with_card").sort_values("decks_with_card")
    fig = px.bar(
        top, x="decks_with_card", y="card_name", orientation="h",
        title=f"Cartas más jugadas en Mainboard — Top {top_n}",
        labels={"decks_with_card": "Mazos que la incluyen", "card_name": "Carta"},
        color="avg_copies",
        color_continuous_scale="YlOrRd",
        hover_data={"avg_copies": ":.1f"},
    )
    fig.update_layout(coloraxis_colorbar_title="Copias<br>promedio", yaxis_title="")
    return fig
