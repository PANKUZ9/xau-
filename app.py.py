import hmac, json, time
from pathlib import Path

import requests
import streamlit as st
import streamlit.components.v1 as components

st.set_page_config(page_title="XAU Dashboard", page_icon="🥇", layout="wide")
st.markdown("<style>.block-container{padding:1rem .8rem 2rem}</style>", unsafe_allow_html=True)

TEMPLATE = Path(__file__).with_name("dashboard.html").read_text(encoding="utf-8")
PAIRS = ["XAUUSD", "XAUEUR", "XAUGBP", "XAUJPY", "XAUAUD", "XAUCHF"]
TFS = {"M15": "15min", "H1": "1h", "H4": "4h", "D1": "1day"}
THEMES = {"Auto": "system", "Dark": "dark", "Light": "light"}

# ---------- access code ----------
code = st.secrets.get("ACCESS_CODE", "")
if code and not st.session_state.get("ok"):
    given = st.query_params.get("code", "")
    if given and hmac.compare_digest(str(given), str(code)):
        st.session_state.ok = True
    else:
        st.title("🥇 XAU Dashboard")
        pw = st.text_input("Access code", type="password")
        if pw and hmac.compare_digest(pw, str(code)):
            st.session_state.ok = True
            st.rerun()
        elif pw:
            st.error("Wrong access code")
        st.stop()

# ---------- controls ----------
c1, c2, c3 = st.columns(3)
pair = c1.selectbox("Pair", PAIRS)
tf = c2.selectbox("Timeframe", list(TFS), index=1)
theme = THEMES[c3.radio("Theme", list(THEMES), horizontal=True)]


@st.cache_data(ttl=100, show_spinner="Loading candles...")
def candles(pair: str, tf: str):
    r = requests.get(
        "https://api.twelvedata.com/time_series",
        params={"symbol": f"{pair[:3]}/{pair[3:]}", "interval": TFS[tf], "outputsize": 300,
                "order": "ASC", "apikey": st.secrets["TWELVE_DATA_KEY"]},
        timeout=15,
    )
    j = r.json()
    if j.get("status") == "error" or "values" not in j:
        raise RuntimeError(j.get("message", "No data returned"))
    return [{"t": b["datetime"], "o": float(b["open"]), "h": float(b["high"]),
             "l": float(b["low"]), "c": float(b["close"]), "v": float(b.get("volume") or 0)}
            for b in j["values"]]


def page(mode: str, boot: dict) -> str:
    return TEMPLATE.replace("__MODE__", mode).replace("__BOOT__", json.dumps(boot))


# TradingView chart: only reloads when pair, timeframe or theme change
components.html(page("tv", {"pair": pair, "tf": tf, "theme": theme}), height=1000, scrolling=True)


@st.fragment(run_every=120)  # refreshes the analysis every 2 minutes
def analysis(pair, tf, theme):
    try:
        data = candles(pair, tf)
    except Exception as e:
        st.error(f"Data error: {e}")
        return
    boot = {"pair": pair, "tf": tf, "theme": theme, "candles": data,
            "time": time.strftime("%H:%M:%S", time.gmtime())}
    components.html(page("an", boot), height=2600, scrolling=True)


analysis(pair, tf, theme)
