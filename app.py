from datetime import datetime
from zoneinfo import ZoneInfo
import streamlit as st
import yfinance as yf
import pandas as pd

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

st.divider()

st.header("NSE Data Validation")

nse_files = st.file_uploader(
    "Upload NSE Bhavcopy CSV Files",
    type=["csv"],
    accept_multiple_files=True
)

if nse_files:

    try:
        nse_data = pd.concat(
            [pd.read_csv(file) for file in nse_files],
            ignore_index=True
        )

        required_columns = [
            "TradDt",
            "TckrSymb",
            "SctySrs",
            "OpnPric",
            "HghPric",
            "LwPric",
            "ClsPric",
            "TtlTradgVol"
        ]

        missing = [
            col for col in required_columns
            if col not in nse_data.columns
        ]

        if missing:
            st.error(f"Missing columns: {missing}")

        else:
            reliance_row = nse_data[
                (nse_data["TckrSymb"] == "RELIANCE") &
                (nse_data["SctySrs"] == "EQ")
            ]

            if reliance_row.empty:
                st.warning("Reliance Industries not found.")

            else:
                st.success(
                    "NSE Bhavcopy uploaded successfully!"
                )

                display_data = reliance_row[
                    required_columns
                ].rename(columns={
                    "TradDt": "Date",
                    "TckrSymb": "Symbol",
                    "SctySrs": "Series",
                    "OpnPric": "Open",
                    "HghPric": "High",
                    "LwPric": "Low",
                    "ClsPric": "Close",
                    "TtlTradgVol": "Volume"
                })

                st.dataframe(
                    display_data,
                    use_container_width=True
                )
                                # Compare NSE with Yahoo Finance

                st.subheader("Yahoo Finance vs NSE Comparison")

                target_date = pd.to_datetime(
                    reliance_row["TradDt"].iloc[0]
                ).date()

                end_date = (
                    pd.Timestamp(target_date) +
                    pd.Timedelta(days=1)
                ).strftime("%Y-%m-%d")

                yahoo_data = yf.Ticker(
                    "RELIANCE.NS"
                ).history(
                    start=str(target_date),
                    end=end_date,
                    auto_adjust=False
                )

                if yahoo_data.empty:

                    st.error(
                        "Yahoo Finance data unavailable for this date."
                    )

                else:

                    yahoo_row = yahoo_data.iloc[-1]

                    nse_row = reliance_row.iloc[0]

                    comparisons = []

                    fields = {
                        "Open": "OpnPric",
                        "High": "HghPric",
                        "Low": "LwPric",
                        "Close": "ClsPric",
                        "Volume": "TtlTradgVol"
                    }

                    for field, nse_column in fields.items():

                        nse_value = float(nse_row[nse_column])
                        yahoo_value = float(yahoo_row[field])

                        if field == "Volume":
                            match = int(nse_value) == int(yahoo_value)
                        else:
                            match = abs(nse_value - yahoo_value) <= 0.01

                        comparisons.append({
                            "Metric": field,
                            "NSE": nse_value,
                            "Yahoo Finance": yahoo_value,
                            "Status": "MATCH" if match else "MISMATCH"
                        })

                    comparison_df = pd.DataFrame(comparisons)

                    st.dataframe(
                        comparison_df,
                        hide_index=True,
                        use_container_width=True
                    )

                    if all(
                        item["Status"] == "MATCH"
                        for item in comparisons
                    ):
                        st.success("All five metrics match!")
                    else:
                        st.error("Data mismatch detected!")

    except Exception as e:
        st.error(f"Unable to read NSE file: {e}")
