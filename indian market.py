import streamlit as st
import yfinance as yf
import pandas as pd
import plotly.graph_objects as go
import plotly.express as px
import datetime

# --- PAGE CONFIGURATION ---
st.set_page_config(
    page_title="🇮🇳 Indian Market Command Center",
    layout="wide",
    initial_sidebar_state="expanded"
)

# --- CUSTOM CSS FOR "TERMINAL" LOOK ---
st.markdown("""
    <style>
    .metric-card {
        background-color: #1E1E1E;
        padding: 15px;
        border-radius: 10px;
        border: 1px solid #333;
    }
    </style>
    """, unsafe_allow_html=True)

# --- DATA CONFIGURATION ---
INDICES = {
    "NIFTY 50": "^NSEI",
    "BANK NIFTY": "^NSEBANK",
    "INDIA VIX": "^INDIAVIX",
    "SENSEX": "^BSESN"
}

GLOBAL_CUES = {
    "USD/INR": "INR=X",
    "Brent Crude": "BZ=F",
    "US 10Y Yield": "^TNX",
    "S&P 500": "^GSPC"
}

# Top 20 Nifty Weights (Proxy for Market Breadth)
NIFTY_HEAVYWEIGHTS = [
    "RELIANCE.NS", "HDFCBANK.NS", "ICICIBANK.NS", "INFY.NS", 
    "ITC.NS", "TCS.NS", "LT.NS", "AXISBANK.NS", "KOTAKBANK.NS", 
    "SBIN.NS", "BHARTIARTL.NS", "BAJFINANCE.NS", "ASIANPAINT.NS", 
    "MARUTI.NS", "HCLTECH.NS", "TITAN.NS", "M&M.NS", "SUNPHARMA.NS", 
    "TATASTEEL.NS", "ULTRACEMCO.NS"
]

# --- HELPER FUNCTIONS ---
@st.cache_data(ttl=60) # Cache for 60 seconds
def get_live_price(ticker):
    try:
        data = yf.Ticker(ticker).history(period="2d")
        if len(data) < 2: return None, None
        current = data['Close'].iloc[-1]
        prev = data['Close'].iloc[-2]
        change = ((current - prev) / prev) * 100
        return current, change
    except:
        return None, None

def get_intraday_chart(ticker):
    data = yf.download(ticker, period="1d", interval="5m", progress=False)
    if data.empty:
        return None
    fig = go.Figure(data=[go.Candlestick(x=data.index,
                open=data['Open'], high=data['High'],
                low=data['Low'], close=data['Close
