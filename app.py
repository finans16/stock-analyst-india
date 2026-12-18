from datetime import datetime
from zoneinfo import ZoneInfo
import streamlit as st
import yfinance as yf

st.write("yfinance installed successfully!")

st.subheader("Market Data Connection Test")


if st.button("Fetch RELIANCE Historical Data"):

    try:
        ticker = yf.Ticker("RELIANCE.NS")
        data = ticker.history(period="10d")

        if data.empty:
            st.warning("No historical data received.")

        else:
            # Convert dates to Indian Standard Time
            if data.index.tz is not None:
                data.index = data.index.tz_convert("Asia/Kolkata")
            else:
                data.index = data.index.tz_localize("Asia/Kolkata")

            today = datetime.now(
                ZoneInfo("Asia/Kolkata")
            ).date()

            # Separate today's data from previous sessions
            completed_data = data[data.index.date < today]
            current_data = data[data.index.date == today]

            st.success("Market data retrieved successfully!")

            # Data Information
            fetched_at = datetime.now(
                ZoneInfo("Asia/Kolkata")
            )

            st.subheader("Data Information")

            col1, col2 = st.columns(2)

            with col1:
                st.metric("Data Source", "Yahoo Finance")

            with col2:
                st.metric(
                    "Last Retrieved (IST)",
                    fetched_at.strftime("%d-%m-%Y %I:%M:%S %p")
                )

            st.caption(
                "Retrieval time indicates when this app fetched the data. "
                "It does not confirm the exact time of the market quote."
            )

            # Completed Trading Sessions
            st.subheader("Completed Trading Sessions")

            if not completed_data.empty:
                st.dataframe(
                    completed_data[
                        ["Open", "High", "Low", "Close", "Volume"]
                    ]
                )
            else:
                st.info("No previous trading-session data available.")

            # Today's Trading Data
            st.subheader("Today's Trading Data")

            if not current_data.empty:
                st.warning(
                    "Today's candle is provisional. "
                    "Its values may change during the trading session."
                )

                st.dataframe(
                    current_data[
                        ["Open", "High", "Low", "Close", "Volume"]
                    ]
                )
            else:
                st.info("No trading data available for today yet.")

    except Exception as e:
        st.error(f"Data retrieval failed: {e}")

    except Exception as e:
        st.error(f"Data retrieval failed: {e}")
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
