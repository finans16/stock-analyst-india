
import streamlit as st
import yfinance as yf

st.write("yfinance installed successfully!")
st.set_page_config(
    page_title="Stock Analyst AI - India",
    page_icon="📈",
    layout="wide"
)

st.title("📈 Stock Analyst AI – India")

st.write(
    "Your personal stock research and analysis "
    "platform for NSE and BSE."
)

st.info(
    "Version 1.0 | Development in progress. "
    "Market data integration is coming next."
)

st.divider()

st.header("🔍 Analyse a Stock")

with st.form("stock_analysis_form"):

    exchange = st.selectbox(
        "Select Exchange",
        ["NSE", "BSE"]
    )

    symbol = st.text_input(
        "Enter Stock Symbol",
        placeholder="Example: RELIANCE"
    )

    horizon = st.selectbox(
        "Select Investment Horizon",
        [
            "Long-term (1–5+ years)",
            "Medium-term (3–12 months)",
            "Short-term (Intraday to a few weeks)"
        ]
    )

    submitted = st.form_submit_button(
        "Analyse Stock",
        use_container_width=True
    )

if submitted:

    if not symbol.strip():
        st.error("Please enter a stock symbol.")

    else:
        st.success("Your analysis request has been received.")

        st.subheader("Analysis Request")

        col1, col2 = st.columns(2)

        with col1:
            st.metric("Exchange", exchange)

        with col2:
            st.metric("Investment Horizon", horizon)

        st.write("**Stock Symbol:**", symbol.upper().strip())

        st.warning(
            "Market data is not connected yet. "
            "No investment recommendation has been generated."
        )

        st.info(
            "Next milestone: Connect verified financial "
            "and historical market data."
        )

st.divider()

st.caption(
    "Stock Analyst AI – India | "
    "Research and decision-support tool. "
    "Not investment advice."
)
