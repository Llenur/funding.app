import streamlit as st
import requests

st.set_page_config(page_title="Funding Threshold Signal", layout="centered")

# -----------------------
# State defaults
# -----------------------
if "funding" not in st.session_state:
    st.session_state.funding = -1.2
    st.session_state.oi = 6
    st.session_state.volatility = 4
    st.session_state.spread = 0.08
    st.session_state.volume = 2
    st.session_state.btcMomentum = -1
    st.session_state.autoMode = False

# -----------------------
# UI
# -----------------------
st.title("Funding Threshold Signal App")
st.caption("Manual + automatic funding-event signal tool")

exchange = st.selectbox("Exchange", ["binance", "bitget", "bybit"])
symbol = st.text_input("Symbol", "1000PEPEUSDT")

# -----------------------
# Fetch function
# -----------------------
def fetch_data():
    try:
        fundingRate = 0
        volumeData = 0
        volatilityData = 0
        oiValue = 0
        spreadCalc = 0

        # =========================
        # BINANCE (FIXED)
        # =========================
        if exchange == "binance":

            funding = requests.get(
                "https://fapi.binance.com/fapi/v1/premiumIndex",
                params={"symbol": symbol},
                timeout=10
            ).json()

            ticker = requests.get(
                "https://fapi.binance.com/fapi/v1/ticker/24hr",
                params={"symbol": symbol},
                timeout=10
            ).json()

            oi = requests.get(
                "https://fapi.binance.com/fapi/v1/openInterest",
                params={"symbol": symbol},
                timeout=10
            ).json()

            fundingRate = float(funding.get("lastFundingRate", 0)) * 100
            volumeData = float(ticker.get("quoteVolume", 0)) / 1_000_000
            volatilityData = abs(float(ticker.get("priceChangePercent", 0)))
            oiValue = float(oi.get("openInterest", 0)) / 1_000_000

            bid = float(ticker.get("bidPrice", 0))
            ask = float(ticker.get("askPrice", 0))
            if ask > 0:
                spreadCalc = ((ask - bid) / ask) * 100

        # =========================
        # BYBIT (FIXED v5)
        # =========================
        elif exchange == "bybit":

            res = requests.get(
                "https://api.bybit.com/v5/market/tickers",
                params={"category": "linear", "symbol": symbol},
                timeout=10
            ).json()

            ticker = res.get("result", {}).get("list", [])
            if ticker:
                t = ticker[0]

                fundingRate = float(t.get("fundingRate", 0)) * 100
                volumeData = float(t.get("turnover24h", 0)) / 1_000_000
                volatilityData = abs(float(t.get("price24hPcnt", 0))) * 100
                oiValue = float(t.get("openInterest", 0)) / 1_000_000

                bid = float(t.get("bid1Price", 0))
                ask = float(t.get("ask1Price", 0))
                if ask > 0:
                    spreadCalc = ((ask - bid) / ask) * 100

        # =========================
        # GATE.IO (ADDED + FIXED)
        # =========================
        elif exchange == "gate":

            res = requests.get(
                "https://api.gateio.ws/api/v4/futures/usdt/tickers",
                timeout=10
            ).json()

            # find symbol inside list
            t = next((x for x in res if x["contract"] == symbol), None)

            if t:

                fundingRate = float(t.get("funding_rate", 0)) * 100
                volumeData = float(t.get("volume_24h_quote", 0)) / 1_000_000
                volatilityData = abs(float(t.get("change_percentage", 0)))
                oiValue = float(t.get("total_size", 0)) / 1_000_000

                bid = float(t.get("highest_bid", 0))
                ask = float(t.get("lowest_ask", 0))
                if ask > 0:
                    spreadCalc = ((ask - bid) / ask) * 100

        # =========================
        # SAVE STATE
        # =========================
        st.session_state.funding = round(fundingRate, 3)
        st.session_state.volume = round(volumeData, 2)
        st.session_state.volatility = round(volatilityData, 2)
        st.session_state.oi = round(oiValue, 2)
        st.session_state.spread = round(spreadCalc, 4)

        st.session_state.autoMode = True

    except Exception as e:
        st.error(f"Fetch failed: {e}")

# -----------------------
# Button
# -----------------------
if st.button("Fetch Exchange Data"):
    fetch_data()

if st.session_state.autoMode:
    st.success("Live metrics loaded successfully")

# -----------------------
# Inputs
# -----------------------
st.subheader("Inputs")

st.session_state.funding = st.number_input("Funding Rate (%)", value=st.session_state.funding)
st.session_state.oi = st.number_input("OI Change (%)", value=st.session_state.oi)
st.session_state.volatility = st.number_input("Volatility (%)", value=st.session_state.volatility)
st.session_state.spread = st.number_input("Spread (%)", value=st.session_state.spread)
st.session_state.volume = st.number_input("Relative Volume", value=st.session_state.volume)
st.session_state.btcMomentum = st.number_input("BTC Momentum (%)", value=st.session_state.btcMomentum)

# -----------------------
# Scoring logic (same as React)
# -----------------------
def calculate_score():
    score = 0
    reasons = []

    f = st.session_state.funding
    oi = st.session_state.oi
    vol = st.session_state.volatility
    sp = st.session_state.spread
    volu = st.session_state.volume
    btc = st.session_state.btcMomentum

    if f <= -1:
        score += 4
        reasons.append("Strong negative funding")

    if f <= -2:
        score += 2
        reasons.append("Extreme funding event")

    if oi >= 3:
        score += 2
        reasons.append("Open interest rising")

    if vol >= 3:
        score += 1
        reasons.append("Good volatility")

    if sp <= 0.3:
        score += 1
        reasons.append("Healthy spread")

    if volu >= 1:
        score += 1
        reasons.append("Strong volume")

    if btc > 1.5:
        score -= 3
        reasons.append("BTC pumping — dangerous for shorts")

    decision = "ENTER TRADE" if score >= 7 else "SKIP TRADE"

    return score, reasons, decision


score, reasons, decision = calculate_score()

# -----------------------
# Output
# -----------------------
st.subheader("Signal Result")

color = "green" if score >= 7 else "orange" if score >= 5 else "red"

st.markdown(f"### Score: :{color}[{score}]")
st.markdown(f"## {decision}")

st.write("### Reasons")
for r in reasons:
    st.write("- " + r)

st.markdown("---")

st.info("""
Recommended:
- Enter around funding timestamp + 0.7 sec
- Avoid large BTC pumps
- Use small leverage initially
- Track results manually
""")
