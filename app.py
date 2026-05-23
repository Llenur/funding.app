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

        if exchange == "binance":
            funding = requests.get(
                f"https://fapi.binance.com/fapi/v1/premiumIndex?symbol={symbol}"
            ).json()

            ticker = requests.get(
                f"https://fapi.binance.com/fapi/v1/ticker/24hr?symbol={symbol}"
            ).json()

            oi = requests.get(
                f"https://fapi.binance.com/fapi/v1/openInterest?symbol={symbol}"
            ).json()

            fundingRate = float(funding["lastFundingRate"]) * 100
            volumeData = float(ticker["quoteVolume"]) / 1_000_000
            volatilityData = abs(float(ticker["priceChangePercent"]))
            oiValue = float(oi["openInterest"]) / 1_000_000

        elif exchange == "bitget":
            funding = requests.get(
                f"https://api.bitget.com/api/v2/mix/market/current-fund-rate?symbol={symbol}&productType=USDT-FUTURES"
            ).json()

            ticker = requests.get(
                f"https://api.bitget.com/api/v2/mix/market/ticker?symbol={symbol}&productType=USDT-FUTURES"
            ).json()

            fundingRate = float(funding["data"][0]["fundingRate"]) * 100
            volumeData = float(ticker["data"][0]["usdtVolume"]) / 1_000_000
            volatilityData = abs(float(ticker["data"][0]["changeUtc24h"])) * 100
            oiValue = float(ticker["data"][0]["holdingAmount"]) / 1_000_000

        elif exchange == "bybit":
            res = requests.get(
                f"https://api.bybit.com/v5/market/tickers?category=linear&symbol={symbol}"
            ).json()

            ticker = res["result"]["list"][0]

            fundingRate = float(ticker["fundingRate"]) * 100
            volumeData = float(ticker["turnover24h"]) / 1_000_000
            volatilityData = abs(float(ticker["price24hPcnt"])) * 100
            oiValue = float(ticker["openInterest"]) / 1_000_000

        st.session_state.funding = round(fundingRate, 2)
        st.session_state.volume = round(volumeData, 2)
        st.session_state.volatility = round(volatilityData, 2)
        st.session_state.oi = round(oiValue, 2)
        st.session_state.spread = round(spreadCalc, 3)
        st.session_state.autoMode = True

    except Exception as e:
        st.error(f"Failed to fetch data: {e}")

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