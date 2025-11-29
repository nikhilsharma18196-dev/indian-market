import streamlit as st
import yfinance as yf
import pandas as pd
import plotly.graph_objects as go
import plotly.express as px
import datetime

# --- 1. PAGE CONFIGURATION (Must be first) ---
st.set_page_config(
    page_title="🇮🇳 Indian Market Command Center",
    layout="wide",
    initial_sidebar_state="expanded"
)

# --- 2. CUSTOM STYLING ---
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

# --- 3. DATA CONFIGURATION ---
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

# Top Nifty Weights (Proxy for Market Breadth)
NIFTY_HEAVYWEIGHTS = [
    "RELIANCE.NS", "HDFCBANK.NS", "ICICIBANK.NS", "INFY.NS", 
    "ITC.NS", "TCS.NS", "LT.NS", "AXISBANK.NS", "KOTAKBANK.NS", 
    "SBIN.NS", "BHARTIARTL.NS", "BAJFINANCE.NS", "ASIANPAINT.NS", 
    "MARUTI.NS", "HCLTECH.NS", "TITAN.NS", "M&M.NS", "SUNPHARMA.NS", 
    "TATASTEEL.NS", "ULTRACEMCO.NS"
]

# --- 4. HELPER FUNCTIONS ---

@st.cache_data(ttl=60)
def get_live_price(ticker):
    """Fetches the latest price and calculates percentage change."""
    try:
        # Fetch 2 days to compare Today vs Yesterday
        ticker_obj = yf.Ticker(ticker)
        data = ticker_obj.history(period="2d")
        
        if len(data) < 2: 
            # Fallback if only 1 day of data is returned (e.g. very early morning)
            if len(data) == 1:
                return data['Close'].iloc[-1], 0.0
            return None, None
            
        current = data['Close'].iloc[-1]
        prev = data['Close'].iloc[-2]
        change = ((current - prev) / prev) * 100
        return current, change
    except Exception as e:
        return None, None

def get_intraday_chart(ticker):
    """Fetches intraday 5m data and creates a candlestick chart."""
    try:
        data = yf.download(ticker, period="1d", interval="5m", progress=False)
        
        if data.empty:
            return None
        
        # Handle potential MultiIndex columns in newer yfinance versions
        if isinstance(data.columns, pd.MultiIndex):
            data.columns = data.columns.droplevel(1)

        # Create Chart
        fig = go.Figure(data=[go.Candlestick(
            x=data.index,
            open=data['Open'], 
            high=data['High'],
            low=data['Low'], 
            close=data['Close'],
            name=ticker
        )])
        
        fig.update_layout(
            xaxis_rangeslider_visible=False, 
            height=350, 
            margin=dict(l=0,r=0,t=20,b=0),
            template="plotly_dark"
        )
        return fig
    except Exception as e:
        st.error(f"Error loading chart: {e}")
        return None

def calculate_market_breadth():
    """Calculates Advance/Decline ratio from heavyweights."""
    try:
        # Download bulk data
        data = yf.download(NIFTY_HEAVYWEIGHTS, period="2d", progress=False)
        
        if data.empty:
            return 0, 0
            
        # Get Closing prices
        closes = data['Close']
        
        if len(closes) < 2:
            return 0, 0
            
        # Compare Today vs Yesterday
        today = closes.iloc[-1]
        yesterday = closes.iloc[-2]
        
        diff = today - yesterday
        
        advances = (diff > 0).sum()
        declines = (diff < 0).sum()
        
        return advances, declines
    except Exception as e:
        return 0, 0

# --- 5. MAIN DASHBOARD UI ---

st.title("📈 Indian Market Dashboard")
st.caption(f"Last Updated: {datetime.datetime.now().strftime('%H:%M:%S')}")

# --- TOP METRICS ---
col1, col2, col3, col4 = st.columns(4)
metrics = [
    ("NIFTY 50", INDICES["NIFTY 50"]), 
    ("BANK NIFTY", INDICES["BANK NIFTY"]), 
    ("INDIA VIX", INDICES["INDIA VIX"]), 
    ("USD/INR", GLOBAL_CUES["USD/INR"])
]

for col, (label, ticker) in zip([col1, col2, col3, col4], metrics):
    price, change = get_live_price(ticker)
    with col:
        if price is not None:
            # Color Logic: Red is usually bad, but for VIX/USDINR, Green is bad.
            is_inverse = label in ["INDIA VIX", "USD/INR"]
            col.metric(
                label, 
                f"{price:,.2f}", 
                f"{change:+.2f}%", 
                delta_color="inverse" if is_inverse else "normal"
            )
        else:
            col.metric(label, "N/A", "0.00%")

st.markdown("---")

# --- TABS LAYOUT ---
tab1, tab2, tab3 = st.tabs(["📊 Market Overview", "🌍 Global Cues", "🔍 Watchlist"])

# TAB 1: OVERVIEW
with tab1:
    row1_col1, row1_col2 = st.columns([3, 1])
    
    with row1_col1:
        st.subheader("Nifty 50 Intraday")
        chart = get_intraday_chart(INDICES["NIFTY 50"])
        if chart:
            st.plotly_chart(chart, use_container_width=True)
        else:
            st.warning("Chart data unavailable (Market might be closed).")
            
    with row1_col2:
        st.subheader("Market Breadth")
        st.caption("Top 20 Heavyweights")
        adv, dec = calculate_market_breadth()
        
        # Donut Chart
        if adv + dec > 0:
            fig_breadth = px.pie(
                names=['Advance', 'Decline'], 
                values=[adv, dec], 
                color=['Advance', 'Decline'],
                color_discrete_map={'Advance':'#00CC96', 'Decline':'#EF553B'},
                hole=0.6
            )
            fig_breadth.update_layout(showlegend=False, height=220, margin=dict(l=0,r=0,t=0,b=0))
            st.plotly_chart(fig_breadth, use_container_width=True)
            st.markdown(f"<h4 style='text-align: center;'>{adv} Green / {dec} Red</h4>", unsafe_allow_html=True)
        else:
            st.info("Breadth data loading...")

# TAB 2: GLOBAL CUES
with tab2:
    st.subheader("Global Factors Impacting India")
    cues_data = []
    
    for name, ticker in GLOBAL_CUES.items():
        p, c = get_live_price(ticker)
        if p is not None:
            status = "Neutral"
            # Simple Logic for Status
            if name == "Brent Crude":
                status = "Negative for India" if c > 0.5 else "Stable"
            elif name == "US 10Y Yield":
                status = "FII Outflow Risk" if p > 4.5 else "Stable"
            elif name == "USD/INR":
                status = "Weak Rupee" if p > 84.0 else "Stable"
                
            cues_data.append({"Factor": name, "Price": p, "Change %": c, "Impact Note": status})
    
    if cues_data:
        df_cues = pd.DataFrame(cues_data)
        st.dataframe(
            df_cues.style.format({"Price": "{:.2f}", "Change %": "{:+.2f}%"}), 
            use_container_width=True,
            hide_index=True
        )
    else:
        st.error("Could not fetch Global Cues.")

# TAB 3: WATCHLIST
with tab3:
    st.subheader("Nifty Heavyweights Performance")
    try:
        # Download live data
        data = yf.download(NIFTY_HEAVYWEIGHTS, period="1d", progress=False)
        
        if not data.empty and 'Close' in data and 'Open' in data:
            current_prices = data['Close'].iloc[-1]
            open_prices = data['Open'].iloc[-1]
            
            # Calculate Change
            changes = ((current_prices - open_prices) / open_prices) * 100
            
            watch_df = pd.DataFrame({
                "Stock": current_prices.index,
                "Price": current_prices.values,
                "Change %": changes.values
            })
            
            # Clean up names (remove .NS)
            watch_df["Stock"] = watch_df["Stock"].str.replace(".NS", "")
            
            # Sort by gainers
            watch_df = watch_df.sort_values(by="Change %", ascending=False)
            
            st.dataframe(
                watch_df.style.format({"Price": "{:.2f}", "Change %": "{:+.2f}%"})
                .background_gradient(subset=["Change %"], cmap="RdYlGn", vmin=-2, vmax=2),
                use_container_width=True,
                hide_index=True
            )
        else:
            st.warning("Watchlist data currently unavailable.")
            
    except Exception as e:
        st.error(f"Error loading watchlist: {e}")

# --- SIDEBAR ---
with st.sidebar:
    st.header("⚙️ Settings")
    if st.button("Refresh Data"):
        st.rerun()
    
    st.info("""
    **Legend:**
    * **India VIX > 15:** High Volatility (Caution)
    * **USD/INR > 84:** Weak Rupee (Negative for Importers)
    * **Brent > $85:** Inflationary (Negative)
    """)
