from html import escape
from urllib.parse import quote

import altair as alt
import pandas as pd
import streamlit as st
from google.adk.runners import Runner
from google.adk.sessions import InMemorySessionService
from google.genai import types

from agent.agent import root_agent
from agent.tools import query_sql

BLUE, SAFFRON, CLAY, GREEN = "#2F3CC9", "#F5A800", "#C2492E", "#0B7A55"
CITY_COLORS = {
    "Agadir": CLAY,
    "Casablanca": BLUE,
    "Marrakech": SAFFRON,
    "Rabat": GREEN,
    "Tanger": "#8A4FBF",
}

# Eight-pointed star tile, inspired by zellige, used in the header.
STAR = (
    '<svg xmlns="http://www.w3.org/2000/svg" width="60" height="60">'
    f'<g fill="{SAFFRON}"><rect x="16" y="16" width="28" height="28"/>'
    '<rect x="16" y="16" width="28" height="28" transform="rotate(45 30 30)"/></g>'
    f'<circle cx="30" cy="30" r="7" fill="{BLUE}"/>'
    '<path d="M0 0h12L0 12zM60 0v12L48 0zM0 60V48l12 12zM60 60H48l12-12z" fill="#fff"/></svg>'
)
ZELLIGE = f"data:image/svg+xml,{quote(STAR)}"

# query_sql returns at most 100 rows: keep every query below that limit.
RATES_SQL = """
    SELECT rate_date, currency, rate_mad, daily_change_pct, moving_avg_7d
    FROM marts.fct_exchange_rates_daily
    WHERE rate_date >= DATE_SUB(CURRENT_DATE(), INTERVAL 60 DAY)
    ORDER BY rate_date
"""
WEATHER_SQL = """
    SELECT weather_date, city, temp_max, temp_min, precipitation_mm
    FROM marts.fct_weather_daily
    WHERE weather_date >= DATE_SUB(CURRENT_DATE(), INTERVAL 14 DAY)
    ORDER BY weather_date
"""
NEWS_SQL = """
    SELECT title, url, source, category, published_date
    FROM marts.dim_articles
    ORDER BY published_at DESC
    LIMIT 60
"""

CAPABILITIES = [
    (
        "Suivre le dirham",
        BLUE,
        "#FFFFFF",
        "Cours de l'euro et du dollar, variation du jour, moyenne sur 7 jours.",
        "Comment évolue le dirham face à l'euro ce mois-ci ?",
    ),
    (
        "Comparer la météo",
        SAFFRON,
        "#2B1D00",
        "Températures et pluie dans cinq grandes villes marocaines.",
        "Quelle ville a eu le plus de pluie ce mois-ci ?",
    ),
    (
        "Retrouver l'actualité",
        CLAY,
        "#FFFFFF",
        "Recherche par le sens dans la presse économique, avec les liens.",
        "Que dit l'actualité sur le prix du poisson avant le Ramadan ?",
    ),
    (
        "Croiser les deux",
        GREEN,
        "#FFFFFF",
        "Les chiffres et les articles réunis dans une seule réponse sourcée.",
        "Le dirham s'est-il apprécié récemment, et que disent les articles ?",
    ),
]


@st.cache_data(ttl=3600)
def load(sql: str) -> pd.DataFrame:
    result = query_sql(sql)
    if "error" in result:
        raise RuntimeError(result["error"])
    df = pd.DataFrame(result["rows"])
    for column in df.columns:
        if column.endswith("_date"):
            df[column] = pd.to_datetime(df[column])
        elif column not in ("currency", "city", "title", "url", "source", "category"):
            df[column] = pd.to_numeric(df[column], errors="coerce")
    return df


def ask_agent(question: str) -> tuple[str, list[str]]:
    """Return the agent's answer and the tool calls it made."""
    runner = Runner(
        app_name="agent",
        agent=root_agent,
        session_service=st.session_state.session_service,
        auto_create_session=True,
    )
    message = types.Content(role="user", parts=[types.Part(text=question)])

    answer, calls = "", []
    for event in runner.run(user_id="user", session_id="chat", new_message=message):
        calls += [f"{call.name}({call.args})" for call in event.get_function_calls()]
        if event.is_final_response() and event.content:
            answer = "".join(part.text or "" for part in event.content.parts)
    return answer or "Pas de réponse. Réessayez.", calls


def tile(label: str, value: str, note: str, background: str, color: str) -> str:
    return (
        f'<div class="tile" style="background:{background};color:{color}">'
        f'<div class="tile-label">{escape(label)}</div>'
        f'<div class="tile-value">{escape(value)}</div>'
        f"<div>{escape(note)}</div></div>"
    )


def show_message(message: dict) -> None:
    with st.chat_message(message["role"]):
        st.markdown(message["content"])
        if message.get("calls"):
            with st.expander("Voir les outils utilisés"):
                for call in message["calls"]:
                    st.code(call, language=None, wrap_lines=True)


def render_header() -> None:
    st.html(f"""
    <style>
      .block-container {{ max-width: 1080px; padding-top: 3.5rem; }}
      .hero {{ background: {BLUE}; color: #fff; border-radius: 18px; padding: 30px 34px;
               position: relative; overflow: hidden; }}
      .hero h1 {{ color: #fff; font-size: 2.6rem; line-height: 1.1; margin: 0 0 8px; padding: 0; }}
      .hero p {{ font-size: 1.08rem; max-width: 33rem; margin: 0; }}
      .hero::after {{ content: ""; position: absolute; right: 0; top: 0; bottom: 0; width: 300px;
                      background: url("{ZELLIGE}") right center / 64px; }}
      .tiles {{ display: grid; grid-template-columns: repeat(auto-fit, minmax(150px, 1fr)); gap: 12px; }}
      .tile {{ border-radius: 14px; padding: 16px 18px; font-size: .92rem; }}
      .tile-label {{ font-weight: 600; }}
      .tile-value {{ font-size: 1.75rem; font-weight: 700; line-height: 1.25; }}
      .can {{ border-radius: 14px; padding: 16px 18px; min-height: 166px; }}
      .stButton button {{ height: auto; min-height: 74px; }}
      .stButton button p {{ white-space: normal; text-align: left; }}
      .can b {{ display: block; font-size: 1.08rem; margin-bottom: 6px; }}
      .article {{ border-left: 5px solid; padding: 4px 0 4px 14px; margin-bottom: 16px; }}
      .article a {{ color: inherit; font-weight: 600; font-size: 1.03rem; text-decoration: none; }}
      .article a:hover {{ text-decoration: underline; }}
      .article div {{ color: inherit; opacity: .72; font-size: .9rem; }}
      @media (max-width: 760px) {{ .hero::after {{ display: none; }} .hero h1 {{ font-size: 2rem; }} }}
    </style>
    <div class="hero">
      <h1>MarocPulse</h1>
      <p>L'économie marocaine en questions. Demandez un chiffre, une explication, ou les deux :
      l'assistant interroge les données et cite ses articles.</p>
    </div>
    """)


def render_tiles(rates: pd.DataFrame, weather: pd.DataFrame, news: pd.DataFrame) -> None:
    tiles = []
    for currency, name, background, color in (
        ("EUR", "1 euro", "#E4E7FB", "#1F2A9E"),
        ("USD", "1 dollar", "#DDF3EA", "#07573C"),
    ):
        last = rates[rates["currency"] == currency].iloc[-1]
        change = f"{last['daily_change_pct']:+.2f} %".replace(".", ",")
        tiles.append(
            tile(
                name,
                f"{last['rate_mad']:.4f} DH".replace(".", ","),
                f"{change} le {last['rate_date']:%d/%m}",
                background,
                color,
            )
        )
    day = weather[weather["weather_date"] == weather["weather_date"].max()]
    hot = day.loc[day["temp_max"].idxmax()]
    tiles.append(
        tile(
            f"Ville la plus chaude le {hot['weather_date']:%d/%m}",
            hot["city"].capitalize(),
            f"{hot['temp_max']:.1f} °C au maximum".replace(".", ","),
            "#FFEFC7",
            "#6B4500",
        )
    )
    tiles.append(
        tile(
            "Dernier article",
            f"{news['published_date'].max():%d/%m/%Y}",
            f"{news['source'].nunique()} médias suivis",
            "#FBE3DC",
            "#8A2E18",
        )
    )
    st.html(f'<div class="tiles">{"".join(tiles)}</div>')


def render_assistant() -> None:
    st.subheader("Ce que vous pouvez demander")
    for column, (title, background, color, text, example) in zip(st.columns(4), CAPABILITIES):
        with column:
            st.html(
                f'<div class="can" style="background:{background};color:{color}">'
                f"<b>{escape(title)}</b>{escape(text)}</div>"
            )
            if st.button(example, key=example, width="stretch"):
                st.session_state.pending = example

    history = st.container()
    typed = st.chat_input("Posez votre question en français, en darija ou en anglais")
    question = typed or st.session_state.pop("pending", None)

    with history:
        for message in st.session_state.messages:
            show_message(message)
        if question:
            user_message = {"role": "user", "content": question}
            st.session_state.messages.append(user_message)
            show_message(user_message)
            with st.spinner("Je consulte les données et les articles..."):
                try:
                    answer, calls = ask_agent(question)
                except Exception as error:
                    answer, calls = f"La question n'a pas abouti : {error}", []
            reply = {"role": "assistant", "content": answer, "calls": calls}
            st.session_state.messages.append(reply)
            show_message(reply)

    st.caption(
        "L'assistant peut se tromper : vérifiez les liens cités. "
        "Il ne connaît que le dirham, la météo de cinq villes et les articles collectés."
    )


def render_rates(rates: pd.DataFrame) -> None:
    st.subheader("Prix de l'euro et du dollar en dirhams")
    st.write("Quand la courbe monte, le dirham s'affaiblit. En pointillé : la moyenne sur 7 jours.")
    for column, currency, color in zip(st.columns(2), ("EUR", "USD"), (BLUE, GREEN)):
        base = alt.Chart(rates[rates["currency"] == currency]).encode(
            x=alt.X("rate_date:T", title=None, axis=alt.Axis(format="%d/%m", tickCount=5)),
            tooltip=[
                alt.Tooltip("rate_date:T", title="Date", format="%d/%m/%Y"),
                alt.Tooltip("rate_mad:Q", title="Cours", format=".4f"),
                alt.Tooltip("daily_change_pct:Q", title="Variation %", format="+.2f"),
            ],
        )
        scale = alt.Scale(zero=False)
        line = base.mark_line(color=color, strokeWidth=3).encode(
            y=alt.Y("rate_mad:Q", title="Dirhams", scale=scale)
        )
        average = base.mark_line(color="#8A90B0", strokeDash=[5, 4]).encode(
            y=alt.Y("moving_avg_7d:Q", scale=scale)
        )
        with column:
            st.markdown(f"**{currency} / MAD**")
            st.altair_chart((line + average).properties(height=290))
    st.caption(
        "Source : Bank Al-Maghrib, via Frankfurter. Pas de cours le week-end ni les jours fériés."
    )


def render_weather(weather: pd.DataFrame) -> None:
    df = weather.assign(Ville=weather["city"].str.capitalize())
    city_scale = alt.Scale(domain=list(CITY_COLORS), range=list(CITY_COLORS.values()))
    color = alt.Color(
        "Ville:N",
        scale=city_scale,
        legend=alt.Legend(orient="top", title=None),
    )
    left, right = st.columns([3, 2])
    with left:
        st.subheader("Température maximale")
        st.altair_chart(
            alt.Chart(df)
            .mark_line(strokeWidth=3, point=True)
            .encode(
                x=alt.X(
                    "weather_date:T",
                    title=None,
                    axis=alt.Axis(format="%d/%m", tickCount=6),
                ),
                y=alt.Y("temp_max:Q", title="°C", scale=alt.Scale(zero=False)),
                color=color,
                tooltip=[
                    "Ville",
                    alt.Tooltip("weather_date:T", title="Date", format="%d/%m/%Y"),
                    alt.Tooltip("temp_max:Q", title="Max °C"),
                ],
            )
            .properties(height=320)
        )
    with right:
        st.subheader("Pluie cumulée")
        rain = df.groupby("Ville", as_index=False)["precipitation_mm"].sum()
        st.altair_chart(
            alt.Chart(rain)
            .mark_bar(cornerRadiusEnd=6)
            .encode(
                x=alt.X("precipitation_mm:Q", title="mm"),
                y=alt.Y("Ville:N", title=None, sort="-x"),
                color=alt.Color("Ville:N", scale=city_scale, legend=None),
                tooltip=[
                    "Ville",
                    alt.Tooltip("precipitation_mm:Q", title="mm", format=".1f"),
                ],
            )
            .properties(height=320)
        )
    st.caption(
        f"Du {df['weather_date'].min():%d/%m} au {df['weather_date'].max():%d/%m/%Y}. Source : Open-Meteo."
    )


def render_news(news: pd.DataFrame) -> None:
    st.subheader("Derniers articles collectés")
    colors = {
        "finance": BLUE,
        "agriculture": GREEN,
        "tourisme": SAFFRON,
        "energie": SAFFRON,
    }
    chosen = st.pills("Filtrer par thème", sorted(news["category"].unique()), key="category")
    shown = news[news["category"] == chosen] if chosen else news
    for row in shown.head(15).itertuples():
        if not row.url.startswith(("http://", "https://")):
            continue
        st.html(
            f'<div class="article" style="border-color:{colors.get(row.category, CLAY)}">'
            f'<a href="{escape(row.url)}" target="_blank" rel="noopener">{escape(row.title)}</a>'
            f"<div>{escape(row.source)}, {row.published_date:%d/%m/%Y}, {escape(row.category)}</div></div>"
        )


st.set_page_config(page_title="MarocPulse", page_icon="📈", layout="wide")
if "messages" not in st.session_state:
    st.session_state.messages = []
    st.session_state.session_service = InMemorySessionService()

rates, weather, news = load(RATES_SQL), load(WEATHER_SQL), load(NEWS_SQL)

render_header()
render_tiles(rates, weather, news)
tab_assistant, tab_rates, tab_weather, tab_news = st.tabs(
    ["Assistant", "Dirham", "Météo", "Actualités"]
)
with tab_assistant:
    render_assistant()
with tab_rates:
    render_rates(rates)
with tab_weather:
    render_weather(weather)
with tab_news:
    render_news(news)
