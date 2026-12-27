from datetime import datetime
from zoneinfo import ZoneInfo
import streamlit as st
import yfinance as yf
import pandas as pd
import requests
import zipfile
from io import BytesIO

def fetch_nse_bhavcopy(trading_date):

    date_str = pd.Timestamp(trading_date).strftime("%Y%m%d")

    url = (
        "https://nsearchives.nseindia.com/content/cm/"
        f"BhavCopy_NSE_CM_0_0_0_{date_str}_F_0000.csv.zip"
    )

    headers = {
        "User-Agent": (
            "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
            "AppleWebKit/537.36 Chrome/131.0.0.0 Safari/537.36"
        ),
        "Accept": "*/*",
        "Referer": "https://www.nseindia.com/"
    }

    response = requests.get(
        url,
        headers=headers,
        timeout=30
    )

    response.raise_for_status()

    if not response.content.startswith(b"PK"):
        raise ValueError(
            "NSE did not return a valid ZIP file."
        )

    with zipfile.ZipFile(BytesIO(response.content)) as archive:

        csv_files = [
            name for name in archive.namelist()
            if name.lower().endswith(".csv")
        ]

        if not csv_files:
            raise ValueError(
                "No CSV file found inside NSE Bhavcopy ZIP."
            )

        with archive.open(csv_files[0]) as csv_file:
            bhavcopy_data = pd.read_csv(csv_file)

    return bhavcopy_data

def fetch_nse_equity_data(trading_date):

    bhavcopy_data = fetch_nse_bhavcopy(trading_date)

    nse_equity_data = bhavcopy_data[
        bhavcopy_data["SctySrs"] == "EQ"
    ].copy()

    nse_equity_data = nse_equity_data.rename(
        columns={
            "TradDt": "Date",
            "TckrSymb": "Symbol",
            "OpnPric": "Open",
            "HghPric": "High",
            "LwPric": "Low",
            "ClsPric": "Close"
        }
    )

    nse_equity_data["Date"] = pd.to_datetime(
        nse_equity_data["Date"]
    )

    return nse_equity_data[
        ["Date", "Symbol", "Open", "High", "Low", "Close"]
    ]


def fetch_nse_bhavcopy_range(start_date, end_date):

    start_date = pd.Timestamp(start_date).normalize()
    end_date = pd.Timestamp(end_date).normalize()

    if start_date > end_date:
        raise ValueError("Start date cannot be after end date.")

    holiday_dates = pd.DatetimeIndex([])

    for year in range(start_date.year, end_date.year + 1):

        yearly_holidays = fetch_nse_holidays(year)

        holiday_dates = holiday_dates.union(
            yearly_holidays
        )

    trading_dates = pd.bdate_range(
        start=start_date,
        end=end_date
    ).difference(holiday_dates)

    if len(trading_dates) == 0:
        raise ValueError("No NSE trading dates found in this range.")

    bhavcopy_list = []

    for trading_date in trading_dates:

        try:
            daily_data = fetch_nse_bhavcopy(trading_date)
            bhavcopy_list.append(daily_data)

        except Exception as e:
            raise RuntimeError(
                f"Failed to download NSE Bhavcopy for "
                f"{trading_date.strftime('%d-%m-%Y')}: {e}"
            )

    return pd.concat(
        bhavcopy_list,
        ignore_index=True
    )

@st.cache_data(ttl=86400)
def fetch_nse_holidays(year):
    url = (
        "https://www.nseindia.com/api/"
        f"holiday-master?type=trading&year={year}"
    )

    headers = {
        "User-Agent": (
            "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
            "AppleWebKit/537.36 Chrome/131.0.0.0 Safari/537.36"
        ),
        "Accept": "application/json, text/javascript, */*",
        "Referer": (
            "https://www.nseindia.com/"
            "resources/exchange-communication-holidays"
        )
    }

    session = requests.Session()

    session.get(
        "https://www.nseindia.com/",
        headers=headers,
        timeout=20
    )

    response = session.get(
        url,
        headers=headers,
        timeout=20
    )

    response.raise_for_status()

    holiday_data = response.json()

    if "CM" not in holiday_data:
        raise ValueError("NSE Capital Market holiday data not found.")

    holidays = pd.to_datetime(
        [
            item["tradingDate"]
            for item in holiday_data["CM"]
        ],
        format="%d-%b-%Y",
        errors="coerce"
    )

    if holidays.isna().any():
        raise ValueError("Some NSE holiday dates could not be parsed.")

    return holidays.normalize()

st.subheader("NSE Holiday Calendar Connection Test")

if st.button("Test NSE Holiday Fetch"):

    try:
        holidays = fetch_nse_holidays(2026)

        st.success(
            f"Successfully retrieved {len(holidays)} NSE holidays for 2026."
        )

        st.dataframe(
            pd.DataFrame({
                "NSE Holiday Date": holidays.strftime("%d-%m-%Y")
            }),
            hide_index=True,
            use_container_width=True
        )

    except Exception as e:
        st.error(f"NSE holiday retrieval failed: {e}")

st.subheader("NSE Bhavcopy Download Test")

if st.button("Test NSE Bhavcopy Download"):

    try:
        bhavcopy_data = fetch_nse_bhavcopy("2026-12-18")

        st.success("NSE Bhavcopy downloaded successfully!")

        st.write(
            f"Total records downloaded: {len(bhavcopy_data)}"
        )

        st.write("Columns received from NSE:")
        st.write(list(bhavcopy_data.columns))

        st.dataframe(
            bhavcopy_data.head(5),
            use_container_width=True
        )
        
        reliance_data = bhavcopy_data[
        (bhavcopy_data["TckrSymb"] == "RELIANCE") &
        (bhavcopy_data["SctySrs"] == "EQ")
        ]

        nse_equity_data = bhavcopy_data[
        (bhavcopy_data["SctySrs"] == "EQ")
        ].copy()
        
        nse_equity_data = nse_equity_data.rename(
            columns={"TradDt": "Date",
                     "TckrSymb": "Symbol",
                     "OpnPric": "Open",
                     "HghPric": "High",
                     "LwPric": "Low",
                     "ClsPric": "Close"
                    }
        )
        
        st.subheader("Standardized NSE Equity Data")
        st.dataframe(
            nse_equity_data[
            ["Date", "Symbol", "Open", "High", "Low", "Close"]
            ].head(10),
            use_container_width=True
        )

        # THE NEW RELIANCE VERIFICATION CODE
        reliance_standardized = nse_equity_data[
        nse_equity_data["Symbol"] == "RELIANCE"
        ]
        st.subheader("Reliance Standardized Price Verification")
        st.dataframe(
            reliance_standardized[
            ["Date", "Symbol", "Open", "High", "Low", "Close"]
            ],
            use_container_width=True
        )
        
        st.subheader("Reliance Equity Verification")
        st.write(f"Reliance records found: {len(reliance_data)}")
        st.dataframe(
            reliance_data,
            use_container_width=True
        )
        st.subheader("Reliance Complete Data Fields")
        st.dataframe(
            reliance_data.T,
            use_container_width=True
        )

    except Exception as e:
        st.error(f"NSE Bhavcopy download failed: {e}")

st.subheader("NSE Standardized Data Function Test")

if st.button("Test NSE Equity Data Function"):

    try:
        equity_data = fetch_nse_equity_data("2026-12-18")

        st.success("NSE equity data function working successfully!")

        st.write(
            f"Total equity records: {len(equity_data)}"
        )

        st.dataframe(
            equity_data.head(10),
            use_container_width=True
        )

    except Exception as e:
        st.error(f"NSE equity data function failed: {e}")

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
st.subheader("NSE Data Source")

nse_source = st.radio(
    "Choose NSE data source:",
    ["Manual CSV Upload", "Automatic NSE Download"],
    horizontal=True
)

if nse_source == "Automatic NSE Download":

    today = datetime.now(
        ZoneInfo("Asia/Kolkata")
    ).date()

    selected_date_range = st.date_input(
        "Select NSE Bhavcopy Date Range",
        value=(
            today - pd.Timedelta(days=7),
            today
        ),
        max_value=today
    )


load_automatic_data = st.button(
    "Load NSE Data for Validation"
)
    

if "nse_data" not in st.session_state:
    st.session_state.nse_data = None

if "nse_loaded_source" not in st.session_state:
    st.session_state.nse_loaded_source = nse_source

if st.session_state.nse_loaded_source != nse_source:
    st.session_state.nse_data = None
    st.session_state.nse_loaded_source = nse_source


if nse_source == "Manual CSV Upload":

    nse_files = st.file_uploader(
        "Upload NSE Bhavcopy CSV Files",
        type=["csv"],
        accept_multiple_files=True
    )

    if nse_files:

        try:
            st.session_state.nse_data = pd.concat(
                [pd.read_csv(file) for file in nse_files],
                ignore_index=True
            )

        except Exception as e:
            st.exception(e)


elif nse_source == "Automatic NSE Download":

    if load_automatic_data:

        try:
            start_date, end_date = selected_date_range

            st.session_state.nse_data = fetch_nse_bhavcopy_range(
                start_date,
                end_date
            )

            st.success(
                "NSE Bhavcopy downloaded successfully!"
            )

            st.write(
                f"Total records downloaded: "
                f"{len(st.session_state.nse_data)}"
            )

        except Exception as e:
            st.exception(e)


nse_data = st.session_state.nse_data

if nse_data is not None:
    try:
        st.subheader("Duplicate Record Check")

        duplicate_records = nse_data[
            nse_data.duplicated(
                subset=["TradDt", "TckrSymb", "SctySrs"],
                keep=False
            )
        ]

        if duplicate_records.empty:
            st.success("No duplicate stock/date records found.")
        else:
            st.warning(
                f"{len(duplicate_records)} duplicate records detected."
            )

            st.dataframe(
                duplicate_records[
                    ["TradDt", "TckrSymb", "SctySrs"]
                ],
                hide_index=True,
                use_container_width=True
            )

        st.subheader("OHLC Data Integrity Check")

        invalid_ohlc = nse_data[
            (nse_data["HghPric"] < nse_data["LwPric"]) |
            (nse_data["HghPric"] < nse_data["OpnPric"]) |
            (nse_data["HghPric"] < nse_data["ClsPric"]) |
            (nse_data["LwPric"] > nse_data["OpnPric"]) |
            (nse_data["LwPric"] > nse_data["ClsPric"]) |
            (nse_data["TtlTradgVol"] < 0)
        ]

        if invalid_ohlc.empty:
            st.success("All OHLC and volume integrity checks passed.")
        else:
            st.warning(
                f"{len(invalid_ohlc)} records failed integrity checks."
            )

            st.dataframe(
                invalid_ohlc[
                    [
                        "TradDt",
                        "TckrSymb",
                        "OpnPric",
                        "HghPric",
                        "LwPric",
                        "ClsPric",
                        "TtlTradgVol"
                    ]
                ],
                hide_index=True,
                use_container_width=True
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
            st.subheader("Missing-Value Detection")

            required_data_columns = [
                "TradDt",
                "TckrSymb",
                "SctySrs",
                "OpnPric",
                "HghPric",
                "LwPric",
                "ClsPric",
                "TtlTradgVol"
            ]

            missing_data = nse_data.loc[
                nse_data["SctySrs"] == "EQ",
                required_data_columns
            ].replace(
                r"^\s*$",
                pd.NA,
                regex=True
            )

            missing_records = missing_data[
                missing_data.isna().any(axis=1)
            ]

            if missing_records.empty:
                st.success(
                    "No missing values found in required NSE fields."
                )
            else:
                st.warning(
                    f"{len(missing_records)} records contain missing values."
                )

                st.dataframe(
                    missing_records,
                    hide_index=True,
                    use_container_width=True
                )

            # Missing Trading-Date Detection
            st.subheader("Missing Trading-Date Detection")

            equity_data = nse_data[
                nse_data["SctySrs"] == "EQ"
            ].copy()

            equity_data["ParsedDate"] = pd.to_datetime(
                equity_data["TradDt"].astype(str).str.split().str[0],
                errors="coerce"
            )

            available_dates = pd.DatetimeIndex(
                equity_data["ParsedDate"].dropna().dt.normalize().unique()
            ).sort_values()

            
            if len(available_dates) >= 2:

                holiday_dates = pd.DatetimeIndex([])
                calendar_loaded = True

                first_year = available_dates.min().year
                last_year = available_dates.max().year

                for year in range(first_year, last_year + 1):
                    try:
                        yearly_holidays = fetch_nse_holidays(year)
                        holiday_dates = holiday_dates.union(
                            yearly_holidays
                        )
                    except Exception as e:
                        calendar_loaded = False
                        st.error(
                            f"Could not retrieve NSE holiday calendar "
                            f"for {year}: {e}"
                        )
                        break

                if calendar_loaded:

                    expected_weekdays = pd.date_range(
                        start=available_dates.min(),
                        end=available_dates.max(),
                        freq="B"
                    )

                    expected_trading_dates = expected_weekdays.difference(
                        holiday_dates
                    )

                    missing_dates = expected_trading_dates.difference(
                        available_dates
                    )

                    if len(missing_dates) == 0:
                        st.success(
                            "No missing trading dates detected."
                        )
                    else:
                        st.warning(
                            f"{len(missing_dates)} potential missing "
                            f"trading dates detected."
                        )

                        st.dataframe(
                            pd.DataFrame({
                                "Potential Missing Date": [
                                    date.strftime("%d-%m-%Y")
                                    for date in missing_dates
                                ]
                            }),
                            hide_index=True,
                            use_container_width=True
                        )

            else:
                st.info(
                    "At least two different trading dates are required "
                    "to check for missing dates."
                )

            
            st.subheader("Data Freshness Check")

            if len(available_dates) > 0:

                latest_available_date = available_dates.max()

                today = pd.Timestamp(
                    datetime.now(
                        ZoneInfo("Asia/Kolkata")
                    ).date()
                )

                st.write(
                    f"Latest available NSE data: "
                    f"**{latest_available_date.strftime('%d-%m-%Y')}**"
                )

                holiday_dates = pd.DatetimeIndex([])
                calendar_loaded = True

                first_year = latest_available_date.year
                last_year = today.year

                for year in range(first_year, last_year + 1):
                    try:
                        yearly_holidays = fetch_nse_holidays(year)
                        holiday_dates = holiday_dates.union(
                            yearly_holidays
                        )
                    except Exception as e:
                        calendar_loaded = False
                        st.error(
                            f"Could not retrieve NSE holiday calendar "
                            f"for {year}: {e}"
                        )
                        break

                if calendar_loaded:

                    expected_trading_dates = pd.bdate_range(
                        start=latest_available_date + pd.Timedelta(days=1),
                        end=today
                    )

                    expected_trading_dates = (
                        expected_trading_dates.difference(holiday_dates)
                    )

                    stale_sessions = len(expected_trading_dates)

                    st.metric(
                        "Trading Sessions Behind",
                        stale_sessions
                    )

                    if stale_sessions == 0:
                        st.success("NSE data is up to date.")

                    elif stale_sessions == 1:
                        st.warning(
                            "NSE data is 1 trading session old."
                        )

                    elif stale_sessions <= 3:
                        st.warning(
                            f"NSE data is {stale_sessions} trading sessions old."
                        )

                    else:
                        st.error(
                            f"NSE data is {stale_sessions} trading sessions old. "
                            "Data is too old for reliable short-term analysis."
                        )

                else:
                    st.warning(
                        "Data freshness could not be verified because "
                        "the NSE holiday calendar was unavailable."
                    )

            else:
                st.warning("No valid NSE trading dates available.")

            
            
            available_symbols = sorted(
                nse_data.loc[
                nse_data["SctySrs"] == "EQ",
                "TckrSymb"
                ].dropna().unique()
            )
            
            selected_symbol = st.selectbox(
                "Select NSE Stock to Validate",
                available_symbols
            )
            
            reliance_row = nse_data[
            (nse_data["TckrSymb"] == selected_symbol) &
            (nse_data["SctySrs"] == "EQ")
            ]
            if reliance_row.empty:
                st.warning(f"{selected_symbol} not found.")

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
                                                # Compare multiple dates: NSE vs Yahoo Finance

                st.subheader("Yahoo Finance vs NSE Comparison")

                reliance_row = reliance_row.copy()

                reliance_row["ParsedDate"] = pd.to_datetime(
                    reliance_row["TradDt"].astype(str).str.split().str[0],
                    errors="coerce"
                ).dt.date
                
                min_date = min(reliance_row["ParsedDate"])
                max_date = max(reliance_row["ParsedDate"])

                yahoo_start = min_date.strftime("%Y-%m-%d")
                yahoo_end = (
                    pd.Timestamp(max_date) + pd.Timedelta(days=1)
                ).strftime("%Y-%m-%d")
                
                yahoo_data = yf.Ticker(
                    f"{selected_symbol}.NS"
                ).history(
                    start=yahoo_start,
                    end=yahoo_end,
                    auto_adjust=False
                )

                if yahoo_data.empty:

                    st.error(
                        "Yahoo Finance data unavailable."
                    )

                else:

                    comparison_results = []

                    fields = {
                        "Open": "OpnPric",
                        "High": "HghPric",
                        "Low": "LwPric",
                        "Close": "ClsPric",
                        "Volume": "TtlTradgVol"
                    }

                    for _, nse_row in reliance_row.iterrows():

                        target_date = nse_row["ParsedDate"]

                        yahoo_match = yahoo_data[
                            yahoo_data.index.date == target_date
                        ]

                        for field, nse_column in fields.items():

                            nse_value = float(nse_row[nse_column])

                            if yahoo_match.empty:

                                yahoo_value = None
                                status = "NOT AVAILABLE"

                            else:

                                yahoo_value = float(
                                    yahoo_match.iloc[0][field]
                                )

                                if field == "Volume":
                                    match = (
                                        int(nse_value) ==
                                        int(yahoo_value)
                                    )
                                else:
                                    match = (
                                        abs(nse_value - yahoo_value)
                                        <= 0.01
                                    )

                                status = (
                                    "MATCH" if match else "MISMATCH"
                                )

                            comparison_results.append({
                                "Date": str(target_date),
                                "Metric": field,
                                "NSE": nse_value,
                                "Yahoo Finance": yahoo_value,
                                "Status": status
                            })

                    comparison_df = pd.DataFrame(
                        comparison_results
                    )

                    st.dataframe(
                        comparison_df,
                        hide_index=True,
                        use_container_width=True
                    )

                    st.subheader("Date-wise Validation Summary")
                    date_summary = (
                        comparison_df
                        .groupby(["Date", "Status"])
                        .size()
                        .unstack(fill_value=0)
                    )
                    required_statuses = [
                        "MATCH",
                        "MISMATCH",
                        "NOT AVAILABLE"
                    ]
                    
                    date_summary = date_summary.reindex(
                        columns=required_statuses,
                        fill_value=0
                    )
                    
                    date_summary["Match Rate"] = (
                        date_summary["MATCH"] /
                        (
                            date_summary["MATCH"] +
                            date_summary["MISMATCH"]
                        ).replace(0, pd.NA) * 100
                    ).round(2)
                    
                    st.dataframe(
                        date_summary.reset_index(),
                        hide_index=True,
                        use_container_width=True
                    )

                    matched = (
                        comparison_df["Status"] == "MATCH"
                    ).sum()

                    mismatched = (
                        comparison_df["Status"] == "MISMATCH"
                    ).sum()

                    unavailable = (
                        comparison_df["Status"] == "NOT AVAILABLE"
                    ).sum()

                    compared = matched + mismatched

                    st.subheader("Validation Summary")

                    col1, col2, col3 = st.columns(3)

                    col1.metric(
                        "Company",
                        company_name
                    )
                    
                    col2.metric(
                        "Sector",
                        company_sector
                    )
                    
                    col3.metric(
                        "Industry",
                        company_industry
                    )

                    col1.metric("Matched", int(matched))
                    col2.metric("Mismatched", int(mismatched))
                    col3.metric("Unavailable", int(unavailable))

                    if compared > 0:

                        accuracy = matched / compared * 100

                        st.metric(
                            "Comparison Match Rate",
                            f"{accuracy:.2f}%"
                        )

                    if mismatched > 0:
                        st.error("Data discrepancies detected.")

                    elif unavailable > 0:
                        st.warning(
                            "Some Yahoo Finance records were unavailable."
                        )

                    else:
                        st.success(
                            "All available comparisons match!"
                        )

    except Exception as e:
        st.exception(e)


st.divider()
st.header("Fundamental Analysis")
fundamental_symbol = st.text_input(
    "Enter NSE Stock Symbol",
    value="",
    placeholder="Example: RELIANCE, TCS, INFY, HDFCBANK"
)

if st.button("Fetch Financial Data"):

    if not fundamental_symbol.strip():
        st.warning("Please enter an NSE stock symbol.")

    else:
        try:
            stock = yf.Ticker(
                f"{fundamental_symbol.strip().upper()}.NS"
            )

             # Fetch Company Information

            stock_info = stock.info

            company_name = stock_info.get(
                "longName",
                fundamental_symbol.strip().upper()
            )

            company_sector = stock_info.get(
                "sector",
                "Unknown"
            )

            company_industry = stock_info.get(
                "industry",
                "Unknown"
            )

            # Automatic Business Sector Classification

            sector_text = company_sector.lower()
            industry_text = company_industry.lower()

            if "bank" in industry_text:

                business_group = "Banking"

            elif "insurance" in industry_text:

                business_group = "Insurance"

            elif any(
                keyword in industry_text
                for keyword in [
                    "credit services",
                    "mortgage finance",
                    "consumer finance"
                ]
            ):

                business_group = "NBFC"

            elif (
                "technology" in sector_text
                or any(
                    keyword in industry_text
                    for keyword in [
                        "software",
                        "information technology",
                        "it services"
                    ]
                )
            ):

                business_group = "IT & Technology"

            elif (
                "energy" in sector_text
                or "oil & gas" in industry_text
                or "renewable energy" in industry_text
            ):

                business_group = "Energy"

            elif (
                "healthcare" in sector_text
                or any(
                    keyword in industry_text
                    for keyword in [
                        "pharmaceutical",
                        "biotechnology",
                        "medical care"
                    ]
                )
            ):

                business_group = "Pharmaceuticals & Healthcare"

            elif (
                "consumer defensive" in sector_text
                or "consumer cyclical" in sector_text
                or "consumer goods" in industry_text
            ):

                business_group = "FMCG & Consumer"

            elif any(
                keyword in industry_text
                for keyword in [
                    "engineering & construction",
                    "infrastructure",
                    "building materials"
                ]
            ):

                business_group = "Infrastructure & Construction"

            elif (
                "industrials" in sector_text
                or "basic materials" in sector_text
            ):

                business_group = "Manufacturing"

            else:

                business_group = "Other / Unclassified"

            if company_sector == "Unknown" or company_industry == "Unknown":
                st.warning(
                    "Sector or industry information is unavailable. "
                    "Sector-specific financial analysis cannot be applied."
                )

            st.subheader("Company Information")

            col1, col2, col3 = st.columns(3)

            col1.metric(
                "Company",
                company_name
            )

            col2.metric(
                "Sector",
                company_sector
            )

            col3.metric(
                "Industry",
                company_industry
            )

            st.metric(
                "Business Group",
                business_group
            )
            
            financial_data = stock.financials
            balance_sheet_data = stock.balance_sheet
            cash_flow_data = stock.cashflow

            if financial_data.empty:
                st.warning(
                    "No annual financial data available for this stock."
                )

            else:
                st.success(
                    f"Financial data retrieved for "
                    f"{fundamental_symbol.strip().upper()}."
                )

                st.subheader("Annual Income Statement")
                st.subheader("Annual Balance Sheet")

                if balance_sheet_data.empty:
                    st.warning(
                        "No annual balance sheet data available."
                    )
                else:
                    st.dataframe(
                        balance_sheet_data,
                        use_container_width=True
                    )

                st.dataframe(
                    financial_data,
                    use_container_width=True
                )
                
                # Identify Liquidity-Related Balance Sheet Fields

                liquidity_rows = [
                    item for item in balance_sheet_data.index
                    if "current assets" in str(item).lower()
                    or "current liabilities" in str(item).lower()
                ]

                st.subheader("Liquidity-Related Financial Data")

                if liquidity_rows:
                    st.dataframe(
                        balance_sheet_data.loc[liquidity_rows],
                        use_container_width=True
                    )
                else:
                    st.warning(
                        "Current Assets or Current Liabilities data unavailable."
                    )
                
                # Annual Current Ratio

                if (
                    "Current Assets" in balance_sheet_data.index
                    and "Current Liabilities" in balance_sheet_data.index
                ):

                    current_assets = balance_sheet_data.loc[
                        "Current Assets"
                    ]

                    current_liabilities = balance_sheet_data.loc[
                        "Current Liabilities"
                    ]

                    current_ratio_data = pd.concat(
                        [
                            current_assets.rename("Current Assets"),
                            current_liabilities.rename("Current Liabilities")
                        ],
                        axis=1
                    ).dropna().sort_index()

                    # Retain only valid financial observations
                    current_ratio_data = current_ratio_data[
                        (current_ratio_data["Current Assets"] >= 0)
                        & (current_ratio_data["Current Liabilities"] > 0)
                    ]

                    current_ratio = (
                        current_ratio_data["Current Assets"]
                        / current_ratio_data["Current Liabilities"]
                    )

                    current_ratio = current_ratio.replace(
                        [float("inf"), float("-inf")],
                        float("nan")
                    ).dropna()

                    if not current_ratio.empty:

                        current_ratio_summary = pd.DataFrame({
                            "Financial Year": current_ratio.index.strftime("%Y-%m-%d"),
                            "Current Ratio (x)": current_ratio.values.round(2)
                        })

                        st.subheader("Annual Current Ratio")

                        st.dataframe(
                            current_ratio_summary,
                            hide_index=True,
                            use_container_width=True
                        )

                    else:
                        st.warning(
                            "No valid Current Ratio observations could be calculated. "
                            "Non-negative current assets and positive current liabilities are required."
                        )

                else:
                    st.warning(
                        "Current Assets or Current Liabilities data is unavailable."
                    )

                # Calculate Annual Operating Cash Flow Ratio

                st.subheader("Annual Operating Cash Flow Ratio")

                if (
                    "Operating Cash Flow" in cash_flow_data.index
                    and "Current Liabilities" in balance_sheet_data.index
                ):

                    operating_cash_flow = cash_flow_data.loc[
                        "Operating Cash Flow"
                    ]

                    current_liabilities = balance_sheet_data.loc[
                        "Current Liabilities"
                    ]

                    ocf_ratio_data = pd.concat(
                        [
                            operating_cash_flow.rename("Operating Cash Flow"),
                            current_liabilities.rename("Current Liabilities")
                        ],
                        axis=1
                    ).dropna().sort_index()

                    # Current liabilities must be positive
                    valid_data = ocf_ratio_data[
                        ocf_ratio_data["Current Liabilities"] > 0
                    ]

                    # Preserve negative operating cash flow
                    operating_cash_flow_ratio = (
                        valid_data["Operating Cash Flow"]
                        / valid_data["Current Liabilities"]
                    )

                    operating_cash_flow_ratio = operating_cash_flow_ratio.replace(
                        [float("inf"), float("-inf")],
                        float("nan")
                    ).dropna()

                    if not operating_cash_flow_ratio.empty:

                        ocf_ratio_summary = pd.DataFrame({
                            "Financial Year": operating_cash_flow_ratio.index.strftime("%Y-%m-%d"),
                            "Operating Cash Flow Ratio (x)": operating_cash_flow_ratio.values.round(2)
                        })

                        st.dataframe(
                            ocf_ratio_summary,
                            hide_index=True,
                            use_container_width=True
                        )

                    else:
                        st.warning(
                            "Operating cash flow ratio could not be calculated "
                            "because no valid observations were available."
                        )

                else:
                    st.warning(
                        "Operating cash flow or current liabilities data is unavailable."
                    )

                # Identify Inventory-Related Balance Sheet Fields

                inventory_rows = [
                    item for item in balance_sheet_data.index
                    if "inventory" in str(item).lower()
                ]

                st.subheader("Inventory-Related Financial Data")

                if inventory_rows:
                    st.dataframe(
                        balance_sheet_data.loc[inventory_rows],
                        use_container_width=True
                    )
                else:
                    st.warning(
                        "Inventory data is unavailable in the balance sheet."
                    )

                # Identify Prepaid Expense Fields

                prepaid_rows = [
                    item for item in balance_sheet_data.index
                    if "prepaid" in str(item).lower()
                ]

                st.subheader("Prepaid Expense Financial Data")

                if prepaid_rows:
                    st.dataframe(
                        balance_sheet_data.loc[prepaid_rows],
                        use_container_width=True
                    )
                else:
                    st.info(
                        "No separate prepaid expense field found."
                    )                    

                # Annual Quick Ratio

                required_fields = [
                    "Current Assets",
                    "Current Liabilities",
                    "Inventory",
                    "Prepaid Assets"
                ]

                missing_fields = [
                    field for field in required_fields
                    if field not in balance_sheet_data.index
                ]

                if not missing_fields:

                    quick_ratio_data = pd.concat(
                        [
                            balance_sheet_data.loc["Current Assets"].rename("Current Assets"),
                            balance_sheet_data.loc["Current Liabilities"].rename("Current Liabilities"),
                            balance_sheet_data.loc["Inventory"].rename("Inventory"),
                            balance_sheet_data.loc["Prepaid Assets"].rename("Prepaid Assets")
                        ],
                        axis=1
                    ).sort_index()

                    # Identify years with incomplete data
                    incomplete_years = quick_ratio_data[
                        quick_ratio_data.isna().any(axis=1)
                    ]

                    # Use only years with complete data
                    valid_data = quick_ratio_data.dropna()

                    valid_data = valid_data[
                        (valid_data["Current Assets"] >= 0)
                        & (valid_data["Current Liabilities"] > 0)
                    ]

                    quick_assets = (
                        valid_data["Current Assets"]
                        - valid_data["Inventory"]
                        - valid_data["Prepaid Assets"]
                    )

                    quick_ratio = (
                        quick_assets / valid_data["Current Liabilities"]
                    )

                    quick_ratio = quick_ratio.replace(
                        [float("inf"), float("-inf")],
                        float("nan")
                    ).dropna()

                    st.subheader("Annual Quick Ratio")

                    if not quick_ratio.empty:

                        quick_ratio_summary = pd.DataFrame({
                            "Financial Year": quick_ratio.index.strftime("%Y-%m-%d"),
                            "Quick Ratio (x)": quick_ratio.values.round(2)
                        })

                        st.dataframe(
                            quick_ratio_summary,
                            hide_index=True,
                            use_container_width=True
                        )

                    else:
                        st.warning(
                            "No valid Quick Ratio observations could be calculated."
                        )

                    if not incomplete_years.empty:

                        warning_years = ", ".join(
                            incomplete_years.index.strftime("%Y-%m-%d")
                        )

                        st.warning(
                            f"Complete Quick Ratio data is unavailable for: "
                            f"{warning_years}. These years have been excluded."
                        )

                else:
                    st.warning(
                        "Quick Ratio cannot be calculated because the following "
                        "balance sheet fields are unavailable: "
                        + ", ".join(missing_fields)
                    )
                    
                # Identify Cash-Related Balance Sheet Fields

                cash_rows = [
                    item for item in balance_sheet_data.index
                    if "cash" in str(item).lower()
                    or "short term investment" in str(item).lower()
                ]

                st.subheader("Cash-Related Financial Data")

                if cash_rows:
                    st.dataframe(
                        balance_sheet_data.loc[cash_rows],
                        use_container_width=True
                    )
                else:
                    st.warning(
                        "Cash-related balance sheet data is unavailable."
                    )

                # Calculate Annual Cash Ratio

                st.subheader("Annual Cash Ratio")

                cash_fields = [
                    "Cash Cash Equivalents And Short Term Investments",
                    "Cash And Cash Equivalents",
                    "Other Short Term Investments"
                ]

                if "Current Liabilities" in balance_sheet_data.index:

                    if (
                        "Cash Cash Equivalents And Short Term Investments"
                        in balance_sheet_data.index
                    ):

                        cash_and_investments = balance_sheet_data.loc[
                            "Cash Cash Equivalents And Short Term Investments"
                        ]

                    elif "Cash And Cash Equivalents" in balance_sheet_data.index:

                        if "Other Short Term Investments" in balance_sheet_data.index:

                            cash_data = pd.concat(
                                [
                                    balance_sheet_data.loc[
                                        "Cash And Cash Equivalents"
                                    ].rename("Cash"),
                                    balance_sheet_data.loc[
                                        "Other Short Term Investments"
                                    ].rename("Short Term Investments")
                                ],
                                axis=1
                            )

                            # Require both components to be available
                            cash_and_investments = (
                                cash_data["Cash"]
                                + cash_data["Short Term Investments"]
                            )

                        else:
                            cash_and_investments = balance_sheet_data.loc[
                                "Cash And Cash Equivalents"
                            ]

                    else:
                        cash_and_investments = None

                    if cash_and_investments is not None:

                        cash_ratio_data = pd.concat(
                            [
                                cash_and_investments.rename("Cash and Investments"),
                                balance_sheet_data.loc[
                                    "Current Liabilities"
                                ].rename("Current Liabilities")
                            ],
                            axis=1
                        ).dropna().sort_index()

                        valid_data = cash_ratio_data[
                            (cash_ratio_data["Cash and Investments"] >= 0)
                            & (cash_ratio_data["Current Liabilities"] > 0)
                        ]

                        cash_ratio = (
                            valid_data["Cash and Investments"]
                            / valid_data["Current Liabilities"]
                        )

                        cash_ratio = cash_ratio.replace(
                            [float("inf"), float("-inf")],
                            float("nan")
                        ).dropna()

                        if not cash_ratio.empty:

                            cash_ratio_summary = pd.DataFrame({
                                "Financial Year": cash_ratio.index.strftime("%Y-%m-%d"),
                                "Cash Ratio (x)": cash_ratio.values.round(2)
                            })

                            st.dataframe(
                                cash_ratio_summary,
                                hide_index=True,
                                use_container_width=True
                            )

                        else:
                            st.warning(
                                "No valid Cash Ratio observations could be calculated."
                            )

                    else:
                        st.warning(
                            "Cash and short-term investment data is unavailable."
                        )

                else:
                    st.warning(
                        "Current liabilities data is unavailable."
                    )

                # Calculate Annual Current Ratio

                st.subheader("Annual Current Ratio")

                if (
                    "Current Assets" in balance_sheet_data.index
                    and "Current Liabilities" in balance_sheet_data.index
                ):

                    current_assets = balance_sheet_data.loc[
                        "Current Assets"
                    ]

                    current_liabilities = balance_sheet_data.loc[
                        "Current Liabilities"
                    ]

                    current_ratio = (
                        current_assets / current_liabilities
                    ).where(current_liabilities > 0).dropna()

                    if not current_ratio.empty:

                        current_ratio_summary = pd.DataFrame({
                            "Financial Year": current_ratio.index.strftime("%Y-%m-%d"),
                            "Current Ratio (x)": current_ratio.values.round(2)
                        })

                        st.dataframe(
                            current_ratio_summary,
                            hide_index=True,
                            use_container_width=True
                        )

                    else:
                        st.warning(
                            "Current ratio could not be calculated."
                        )

                else:
                    st.warning(
                        "Current assets or current liabilities data is unavailable."
                    )
                # Identify Interest-Related Financial Fields

                interest_rows = [
                    item for item in financial_data.index
                    if "interest" in str(item).lower()
                ]

                st.subheader("Interest-Related Financial Data")

                if interest_rows:
                    st.dataframe(
                        financial_data.loc[interest_rows],
                        use_container_width=True
                    )
                else:
                    st.warning(
                        "No interest-related fields found in the income statement."
                    )
                
                # Annual Interest Coverage Ratio

                if (
                    "EBIT" in financial_data.index
                    and "Interest Expense" in financial_data.index
                ):

                    ebit = financial_data.loc[
                        "EBIT"
                    ]

                    interest_expense = financial_data.loc[
                        "Interest Expense"
                    ]

                    icr_data = pd.concat(
                        [
                            ebit.rename("EBIT"),
                            interest_expense.rename("Interest Expense")
                        ],
                        axis=1
                    ).dropna().sort_index()

                    # Positive interest expense is required
                    icr_data = icr_data[
                        icr_data["Interest Expense"] > 0
                    ]

                    interest_coverage = (
                        icr_data["EBIT"]
                        / icr_data["Interest Expense"]
                    )

                    interest_coverage = interest_coverage.replace(
                        [float("inf"), float("-inf")],
                        float("nan")
                    ).dropna()

                    if not interest_coverage.empty:

                        icr_summary = pd.DataFrame({
                            "Financial Year": interest_coverage.index.strftime("%Y-%m-%d"),
                            "Interest Coverage Ratio (x)": interest_coverage.values.round(2)
                        })

                        st.subheader("Annual Interest Coverage Ratio")

                        st.dataframe(
                            icr_summary,
                            hide_index=True,
                            use_container_width=True
                        )

                    else:
                        st.warning(
                            "Interest Coverage Ratio could not be calculated. "
                            "Positive interest expense and valid EBIT data are required."
                        )

                else:
                    st.warning(
                        "EBIT or Interest Expense data is unavailable."
                    )

                #Annual Cash Flow Statement

                st.subheader("Annual Cash Flow Statement")

                if cash_flow_data.empty:
                    st.warning(
                        "No annual cash flow data available."
                    )
                else:
                    st.dataframe(
                        cash_flow_data,
                        use_container_width=True
                    )
                
                # Annual Revenue Growth

                if "Total Revenue" in financial_data.index:

                    revenue = financial_data.loc[
                        "Total Revenue"
                    ].dropna().sort_index()

                    revenue_growth = (
                        revenue.pct_change() * 100
                    )

                    revenue_growth = revenue_growth.replace(
                        [float("inf"), float("-inf")],
                        float("nan")
                    ).dropna()

                    revenue_summary = pd.DataFrame({
                        "Financial Year": revenue_growth.index.strftime("%Y-%m-%d"),
                        "Revenue Growth (%)": revenue_growth.values.round(2)
                    })

                    st.subheader("Annual Revenue Growth")

                    st.dataframe(
                        revenue_summary,
                        hide_index=True,
                        use_container_width=True
                    )

                else:
                    st.warning(
                        "Total Revenue data is unavailable."
                    )
                    
                # Annual Net Profit Margin

                if (
                    "Total Revenue" in financial_data.index
                    and "Net Income" in financial_data.index
                ):

                    revenue = financial_data.loc[
                        "Total Revenue"
                    ]

                    net_income = financial_data.loc[
                        "Net Income"
                    ]

                    margin_data = pd.concat(
                        [
                            revenue.rename("Total Revenue"),
                            net_income.rename("Net Income")
                        ],
                        axis=1
                    ).dropna()

                    # Only positive revenue is valid for margin calculation
                    margin_data = margin_data[
                        margin_data["Total Revenue"] > 0
                    ]

                    net_profit_margin = (
                        margin_data["Net Income"]
                        / margin_data["Total Revenue"]
                    ) * 100

                    net_profit_margin = net_profit_margin.replace(
                        [float("inf"), float("-inf")],
                        float("nan")
                    ).dropna().sort_index()

                    if not net_profit_margin.empty:

                        margin_summary = pd.DataFrame({
                            "Financial Year": net_profit_margin.index.strftime("%Y-%m-%d"),
                            "Net Profit Margin (%)": net_profit_margin.values.round(2)
                        })

                        st.subheader("Annual Net Profit Margin")

                        st.dataframe(
                            margin_summary,
                            hide_index=True,
                            use_container_width=True
                        )

                    else:
                        st.warning(
                            "Net Profit Margin could not be calculated. "
                            "Valid positive revenue and net income data are required."
                        )

                else:
                    st.warning(
                        "Net Income or Total Revenue data is unavailable."
                    )                
                
                # Annual EBIT Margin

                if (
                    "Total Revenue" in financial_data.index
                    and "EBIT" in financial_data.index
                ):

                    revenue = financial_data.loc[
                        "Total Revenue"
                    ]

                    ebit = financial_data.loc[
                        "EBIT"
                    ]

                    ebit_data = pd.concat(
                        [
                            revenue.rename("Total Revenue"),
                            ebit.rename("EBIT")
                        ],
                        axis=1
                    ).dropna()

                    # Only positive revenue is valid for margin calculation
                    ebit_data = ebit_data[
                        ebit_data["Total Revenue"] > 0
                    ]

                    ebit_margin = (
                        ebit_data["EBIT"]
                        / ebit_data["Total Revenue"]
                    ) * 100

                    ebit_margin = ebit_margin.replace(
                        [float("inf"), float("-inf")],
                        float("nan")
                    ).dropna().sort_index()

                    if not ebit_margin.empty:

                        ebit_summary = pd.DataFrame({
                            "Financial Year": ebit_margin.index.strftime("%Y-%m-%d"),
                            "EBIT Margin (%)": ebit_margin.values.round(2)
                        })

                        st.subheader("Annual EBIT Margin")

                        st.dataframe(
                            ebit_summary,
                            hide_index=True,
                            use_container_width=True
                        )

                    else:
                        st.warning(
                            "EBIT Margin could not be calculated. "
                            "Valid positive revenue and EBIT data are required."
                        )

                else:
                    st.warning(
                        "EBIT or Total Revenue data is unavailable."
                    )

                # Annual Return on Equity (ROE)

                if (
                    "Common Stock Equity" in balance_sheet_data.index
                    and "Net Income" in financial_data.index
                ):

                    equity = balance_sheet_data.loc[
                        "Common Stock Equity"
                    ].dropna().sort_index()

                    net_income = financial_data.loc[
                        "Net Income"
                    ].dropna()
                    
                    st.write("ROE Validation - Equity Data")
                    st.write(equity)

                    st.write("ROE Validation - Net Income Data")
                    st.write(net_income)

                    roe_results = []

                    for i in range(1, len(equity.index)):

                        previous_date = equity.index[i - 1]
                        current_date = equity.index[i]

                        # Only compare consecutive financial years
                        if current_date.year - previous_date.year != 1:
                            continue

                        if current_date in net_income.index:

                            average_equity = (
                                equity.loc[current_date]
                                + equity.loc[previous_date]
                            ) / 2

                            if average_equity > 0:

                                roe = (
                                    net_income.loc[current_date]
                                    / average_equity
                                ) * 100

                                roe_results.append({
                                    "Financial Year": current_date.strftime("%Y-%m-%d"),
                                    "ROE (%)": round(roe, 2)
                                })

                    if roe_results:

                        roe_summary = pd.DataFrame(roe_results)

                        st.subheader("Annual Return on Equity (ROE)")

                        st.dataframe(
                            roe_summary,
                            hide_index=True,
                            use_container_width=True
                        )

                    else:
                        st.warning(
                            "Insufficient valid data to calculate ROE. "
                            "Positive average equity and consecutive annual "
                            "balance-sheet data are required."
                        )

                else:
                    st.warning(
                        "Common Stock Equity or Net Income data is unavailable."
                    )
                
                # Annual Return on Capital Employed (ROCE)

                if (
                    "Invested Capital" in balance_sheet_data.index
                    and "EBIT" in financial_data.index
                ):

                    invested_capital = balance_sheet_data.loc[
                        "Invested Capital"
                    ].dropna().sort_index()

                    ebit = financial_data.loc[
                        "EBIT"
                    ].dropna()

                    roce_results = []

                    for i in range(1, len(invested_capital.index)):

                        previous_date = invested_capital.index[i - 1]
                        current_date = invested_capital.index[i]

                        # Only compare consecutive financial years
                        if current_date.year - previous_date.year != 1:
                            continue

                        if current_date in ebit.index:

                            average_capital = (
                                invested_capital.loc[current_date]
                                + invested_capital.loc[previous_date]
                            ) / 2

                            if average_capital > 0:

                                roce = (
                                    ebit.loc[current_date]
                                    / average_capital
                                ) * 100

                                roce_results.append({
                                    "Financial Year": current_date.strftime("%Y-%m-%d"),
                                    "ROCE (%)": round(roce, 2)
                                })

                    if roce_results:

                        roce_summary = pd.DataFrame(roce_results)

                        st.subheader("Annual Return on Capital Employed (ROCE)")

                        st.dataframe(
                            roce_summary,
                            hide_index=True,
                            use_container_width=True
                        )

                    else:
                        st.warning(
                            "Insufficient valid data to calculate ROCE. "
                            "Positive average invested capital and consecutive "
                            "annual balance-sheet data are required."
                        )

                else:
                    st.warning(
                        "Invested Capital or EBIT data is unavailable."
                    )
                
                # Annual Debt-to-Equity Ratio

                if (
                    "Total Debt" in balance_sheet_data.index
                    and "Common Stock Equity" in balance_sheet_data.index
                ):

                    total_debt = balance_sheet_data.loc[
                        "Total Debt"
                    ]

                    equity = balance_sheet_data.loc[
                        "Common Stock Equity"
                    ]

                    debt_equity_data = pd.concat(
                        [
                            total_debt.rename("Total Debt"),
                            equity.rename("Common Stock Equity")
                        ],
                        axis=1
                    ).dropna().sort_index()

                    # Identify invalid financial conditions
                    invalid_equity = debt_equity_data[
                        debt_equity_data["Common Stock Equity"] <= 0
                    ]

                    negative_debt = debt_equity_data[
                        debt_equity_data["Total Debt"] < 0
                    ]

                    # Calculate D/E only with valid financial values
                    valid_data = debt_equity_data[
                        (debt_equity_data["Common Stock Equity"] > 0)
                        & (debt_equity_data["Total Debt"] >= 0)
                    ]

                    debt_equity = (
                        valid_data["Total Debt"]
                        / valid_data["Common Stock Equity"]
                    )

                    debt_equity = debt_equity.replace(
                        [float("inf"), float("-inf")],
                        float("nan")
                    ).dropna()

                    if not debt_equity.empty:

                        debt_equity_summary = pd.DataFrame({
                            "Financial Year": debt_equity.index.strftime("%Y-%m-%d"),
                            "Debt-to-Equity Ratio": debt_equity.values.round(2)
                        })

                        st.subheader("Annual Debt-to-Equity Ratio")

                        st.dataframe(
                            debt_equity_summary,
                            hide_index=True,
                            use_container_width=True
                        )

                    else:
                        st.warning(
                            "No valid Debt-to-Equity ratios could be calculated. "
                            "Positive shareholder equity and non-negative total debt are required."
                        )

                    # Display financial risk warnings
                    if not invalid_equity.empty:

                        warning_years = ", ".join(
                            invalid_equity.index.strftime("%Y-%m-%d")
                        )

                        st.warning(
                            f"Zero or negative shareholder equity detected "
                            f"for: {warning_years}. "
                            "Debt-to-Equity ratios for these periods are excluded."
                        )

                    # Display data-quality warning
                    if not negative_debt.empty:

                        warning_years = ", ".join(
                            negative_debt.index.strftime("%Y-%m-%d")
                        )

                        st.warning(
                            f"Negative total debt data detected for: {warning_years}. "
                            "These values require data verification and are excluded "
                            "from Debt-to-Equity calculations."
                        )

                else:
                    st.warning(
                        "Total Debt or Common Stock Equity data is unavailable."
                    )
                
                # Annual Operating Cash Flow Margin

                if (
                    "Operating Cash Flow" in cash_flow_data.index
                    and "Total Revenue" in financial_data.index
                ):

                    operating_cash_flow = cash_flow_data.loc[
                        "Operating Cash Flow"
                    ]

                    revenue = financial_data.loc[
                        "Total Revenue"
                    ]

                    ocf_data = pd.concat(
                        [
                            operating_cash_flow.rename("Operating Cash Flow"),
                            revenue.rename("Total Revenue")
                        ],
                        axis=1
                    ).dropna().sort_index()

                    # Only positive revenue is valid
                    ocf_data = ocf_data[
                        ocf_data["Total Revenue"] > 0
                    ]

                    ocf_margin = (
                        ocf_data["Operating Cash Flow"]
                        / ocf_data["Total Revenue"]
                    ) * 100

                    ocf_margin = ocf_margin.replace(
                        [float("inf"), float("-inf")],
                        float("nan")
                    ).dropna()

                    if not ocf_margin.empty:

                        ocf_summary = pd.DataFrame({
                            "Financial Year": ocf_margin.index.strftime("%Y-%m-%d"),
                            "Operating Cash Flow Margin (%)": ocf_margin.values.round(2)
                        })

                        st.subheader("Annual Operating Cash Flow Margin")

                        st.dataframe(
                            ocf_summary,
                            hide_index=True,
                            use_container_width=True
                        )

                    else:
                        st.warning(
                            "Operating Cash Flow Margin could not be calculated. "
                            "Valid operating cash flow and positive revenue data are required."
                        )

                else:
                    st.warning(
                        "Operating Cash Flow or Total Revenue data is unavailable."
                    )
                
                # Annual Free Cash Flow Margin

                if (
                    "Free Cash Flow" in cash_flow_data.index
                    and "Total Revenue" in financial_data.index
                ):

                    free_cash_flow = cash_flow_data.loc[
                        "Free Cash Flow"
                    ]

                    revenue = financial_data.loc[
                        "Total Revenue"
                    ]

                    fcf_data = pd.concat(
                        [
                            free_cash_flow.rename("Free Cash Flow"),
                            revenue.rename("Total Revenue")
                        ],
                        axis=1
                    ).dropna().sort_index()

                    # Only positive revenue is valid
                    fcf_data = fcf_data[
                        fcf_data["Total Revenue"] > 0
                    ]

                    fcf_margin = (
                        fcf_data["Free Cash Flow"]
                        / fcf_data["Total Revenue"]
                    ) * 100

                    fcf_margin = fcf_margin.replace(
                        [float("inf"), float("-inf")],
                        float("nan")
                    ).dropna()

                    if not fcf_margin.empty:

                        fcf_summary = pd.DataFrame({
                            "Financial Year": fcf_margin.index.strftime("%Y-%m-%d"),
                            "Free Cash Flow Margin (%)": fcf_margin.values.round(2)
                        })

                        st.subheader("Annual Free Cash Flow Margin")

                        st.dataframe(
                            fcf_summary,
                            hide_index=True,
                            use_container_width=True
                        )

                    else:
                        st.warning(
                            "Free Cash Flow Margin could not be calculated. "
                            "Valid free cash flow and positive revenue data are required."
                        )

                else:
                    st.warning(
                        "Free Cash Flow or Total Revenue data is unavailable."
                    )
                
                # Free Cash Flow Consistency Check

                if "Free Cash Flow" in cash_flow_data.index:

                    fcf_values = cash_flow_data.loc[
                        "Free Cash Flow"
                    ].dropna().sort_index()

                    positive_years = (fcf_values > 0).sum()
                    negative_years = (fcf_values < 0).sum()
                    zero_years = (fcf_values == 0).sum()

                    total_years = len(fcf_values)

                    st.subheader("Free Cash Flow Consistency")

                    col1, col2, col3, col4 = st.columns(4)

                    col1.metric(
                        "Positive FCF Years",
                        int(positive_years)
                    )

                    col2.metric(
                        "Negative FCF Years",
                        int(negative_years)
                    )

                    col3.metric(
                        "Zero FCF Years",
                        int(zero_years)
                    )

                    col4.metric(
                        "Available Years",
                        int(total_years)
                    )

                else:
                    st.warning(
                        "Free Cash Flow data is unavailable."
                    )
                    
                # Financial Health Assessment

                st.divider()

                st.subheader("Financial Health Assessment")

                st.info(
                    "Financial health scoring will combine "
                    "profitability, liquidity, debt and cash flow metrics."
                )
                
                # Financial Health Scoring Weights

                profitability_weight = 25
                liquidity_weight = 25
                debt_weight = 25
                cash_flow_weight = 25

                total_weight = (
                    profitability_weight
                    + liquidity_weight
                    + debt_weight
                    + cash_flow_weight
                )

                if total_weight != 100:
                    st.error(
                        "Financial health scoring weights must total 100."
                    )

                # Financial Health Scoring Criteria

                scoring_criteria = {

                    "revenue_growth": {
                        "higher_is_better": True,
                        "thresholds": [0, 5, 10, 15]
                    },

                    "net_profit_margin": {
                        "higher_is_better": True,
                        "thresholds": [0, 5, 10, 20]
                    },

                    "ebit_margin": {
                        "higher_is_better": True,
                        "thresholds": [0, 5, 10, 20]
                    },

                    "roe": {
                        "higher_is_better": True,
                        "thresholds": [0, 5, 10, 20]
                    },

                    "roce": {
                        "higher_is_better": True,
                        "thresholds": [0, 5, 10, 20]
                    },

                    "current_ratio": {
                        "higher_is_better": True,
                        "thresholds": [0.5, 1, 1.5, 2]
                    },

                    "quick_ratio": {
                        "higher_is_better": True,
                        "thresholds": [0.5, 0.75, 1, 1.5]
                    },

                    "cash_ratio": {
                        "higher_is_better": True,
                        "thresholds": [0.1, 0.2, 0.5, 1]
                    },

                    "operating_cash_flow_ratio": {
                        "higher_is_better": True,
                        "thresholds": [0.1, 0.2, 0.5, 1]
                    },

                    "debt_to_equity": {
                        "higher_is_better": False,
                        "thresholds": [0.25, 0.5, 1, 2]
                    },

                    "interest_coverage": {
                        "higher_is_better": True,
                        "thresholds": [1, 2, 3, 5]
                    },

                    "operating_cash_flow_margin": {
                        "higher_is_better": True,
                        "thresholds": [0, 5, 10, 15]
                    },

                    "fcf_margin": {
                        "higher_is_better": True,
                        "thresholds": [0, 5, 10, 15]
                    }
                }

                # Sector-Specific Financial Scoring Configuration

                sector_scoring_config = {

                    "Banking": {

                        "metric_weights": {

                            "roe": 10,
                            "roa": 15,
                            "nim": 15,
                            "gross_npa": 15,
                            "net_npa": 10,
                            "car": 15,
                            "cost_to_income": 10,
                            "casa_ratio": 5,
                            "credit_to_deposit": 5

                        },

                        "total_weight": 100

                    }

                }

                # Validate Sector-Specific Scoring Weights

                for sector, config in sector_scoring_config.items():

                    sector_total_weight = sum(
                        config["metric_weights"].values()
                    )

                    if sector_total_weight != 100:

                        st.error(
                            f"{sector} scoring weights must total 100."
                        )

                # Select Sector-Specific Scoring Configuration

                selected_sector_config = sector_scoring_config.get(
                    business_group
                )

                if selected_sector_config is not None:

                    st.info(
                        f"Sector-specific scoring configuration loaded: "
                        f"{business_group}"
                    )

                else:

                    st.warning(
                        f"No sector-specific scoring configuration available "
                        f"for {business_group}. "
                        "General financial scoring will be used."
                    )
                
                # Financial Metric Scoring Function

                def calculate_metric_score(value, criteria):

                    if pd.isna(value):
                        return None

                    thresholds = criteria["thresholds"]
                    higher_is_better = criteria["higher_is_better"]

                    if higher_is_better:

                        if value <= thresholds[0]:
                            return 0
                        elif value <= thresholds[1]:
                            return 25
                        elif value <= thresholds[2]:
                            return 50
                        elif value <= thresholds[3]:
                            return 75
                        else:
                            return 100

                    else:

                        if value <= thresholds[0]:
                            return 100
                        elif value <= thresholds[1]:
                            return 75
                        elif value <= thresholds[2]:
                            return 50
                        elif value <= thresholds[3]:
                            return 25
                        else:
                            return 0
                # Prepare Latest Financial Metrics for Scoring

                def get_latest_metric_value(metric):

                    if metric is None:
                        return None

                    # Handle Pandas Series
                    if isinstance(metric, pd.Series):

                        metric = metric.dropna()

                        if metric.empty:
                            return None

                        metric = metric.sort_index(ascending=False)

                        return float(metric.iloc[0])

                    # Handle ROE and ROCE result lists
                    if isinstance(metric, list):

                        if not metric:
                            return None

                        latest_row = max(
                            metric,
                            key=lambda row: pd.to_datetime(
                                row["Financial Year"]
                            )
                        )

                        for key, value in latest_row.items():

                            if key != "Financial Year":
                                return float(value)

                        return None

                    # Handle individual numeric values
                    if pd.api.types.is_scalar(metric):

                        if pd.isna(metric):
                            return None

                        return float(metric)

                    return None


                metric_data = {

                    "revenue_growth": locals().get("revenue_growth"),
                    "net_profit_margin": locals().get("net_profit_margin"),
                    "ebit_margin": locals().get("ebit_margin"),
                    "roe": locals().get("roe_results"),
                    "roce": locals().get("roce_results"),
                    "current_ratio": locals().get("current_ratio"),
                    "quick_ratio": locals().get("quick_ratio"),
                    "cash_ratio": locals().get("cash_ratio"),
                    "operating_cash_flow_ratio": locals().get("operating_cash_flow_ratio"),
                    "debt_to_equity": locals().get("debt_equity"),
                    "interest_coverage": locals().get("interest_coverage"),
                    "operating_cash_flow_margin": locals().get("ocf_margin"),
                    "fcf_margin": locals().get("fcf_margin")
                }

                latest_metrics = {

                    metric_name: get_latest_metric_value(metric_value)

                    for metric_name, metric_value in metric_data.items()
                }
                # Calculate Individual Financial Metric Scores

                metric_scores = {}

                for metric_name, metric_value in latest_metrics.items():

                    if metric_value is not None:

                        metric_scores[metric_name] = (
                            calculate_metric_score(
                                metric_value,
                                scoring_criteria[metric_name]
                            )
                        )

                    else:

                        metric_scores[metric_name] = None


                # Display Individual Metric Scores

                st.subheader("Individual Financial Metric Scores")

                metric_score_table = pd.DataFrame({

                    "Financial Metric": list(metric_scores.keys()),

                    "Latest Value": [
                        latest_metrics[name]
                        for name in metric_scores
                    ],

                    "Score (out of 100)": [
                        metric_scores[name]
                        if metric_scores[name] is not None
                        else "Not Available"
                        for name in metric_scores
                    ]

                })

                st.dataframe(
                    metric_score_table,
                    hide_index=True,
                    use_container_width=True
                )
                
                # Financial Health Category Mapping

                category_metrics = {

                    "Profitability": [
                        "revenue_growth",
                        "net_profit_margin",
                        "ebit_margin",
                        "roe",
                        "roce"
                    ],

                    "Liquidity": [
                        "current_ratio",
                        "quick_ratio",
                        "cash_ratio"
                    ],

                    "Debt": [
                        "debt_to_equity",
                        "interest_coverage"
                    ],

                    "Cash Flow": [
                        "operating_cash_flow_ratio",
                        "operating_cash_flow_margin",
                        "fcf_margin"
                    ]
                }


                # Calculate Financial Health Category Scores

                category_scores = {}

                for category, metrics in category_metrics.items():

                    available_scores = [
                        metric_scores[metric]
                        for metric in metrics
                        if metric_scores.get(metric) is not None
                    ]

                    if available_scores:

                        category_scores[category] = round(
                            sum(available_scores) / len(available_scores),
                            2
                        )

                    else:

                        category_scores[category] = None


                # Display Financial Health Category Scores

                st.subheader("Financial Health Category Scores")

                category_summary = pd.DataFrame({

                    "Category": list(category_scores.keys()),

                    "Score (out of 100)": [
                        category_scores[category]
                        if category_scores[category] is not None
                        else "Not Available"
                        for category in category_scores
                    ],

                    "Available Metrics": [
                        sum(
                            metric_scores[metric] is not None
                            for metric in category_metrics[category]
                        )
                        for category in category_scores
                    ],

                    "Total Metrics": [
                        len(category_metrics[category])
                        for category in category_scores
                    ]

                })

                st.dataframe(
                    category_summary,
                    hide_index=True,
                    use_container_width=True
                )
                
                # Overall Financial Health Score

                category_weights = {

                    "Profitability": profitability_weight,
                    "Liquidity": liquidity_weight,
                    "Debt": debt_weight,
                    "Cash Flow": cash_flow_weight
                }

                # Calculate Metric-Level Data Coverage

                total_metrics_count = sum(
                    len(metrics)
                    for metrics in category_metrics.values()
                )

                available_metrics_count = sum(
                    metric_scores[metric] is not None
                    for metrics in category_metrics.values()
                    for metric in metrics
                )

                data_coverage = (
                    available_metrics_count / total_metrics_count
                ) * 100

                # Adjust Category Weights Based on Data Availability

                effective_category_weights = {}

                for category, metrics in category_metrics.items():

                    available_count = sum(
                        metric_scores[metric] is not None
                        for metric in metrics
                    )

                    category_coverage = (
                        available_count / len(metrics)
                    )

                    effective_category_weights[category] = (
                        category_weights[category] * category_coverage
                    )

                available_weight = sum(
                    effective_category_weights.values()
                )

                # Calculate Overall Financial Health Score

                if available_weight > 0:

                    overall_score = sum(
                        category_scores[category]
                        * effective_category_weights[category]
                        for category in category_scores
                        if category_scores[category] is not None
                    ) / available_weight

                    st.divider()

                    st.subheader("Overall Financial Health Score")

                    col1, col2, col3 = st.columns(3)

                    col1.metric(
                        "Financial Health Score",
                        f"{overall_score:.2f} / 100"
                    )

                    col2.metric(
                        "Metric Data Coverage",
                        f"{data_coverage:.2f}%"
                    )

                    col3.metric(
                        "Available Metrics",
                        f"{available_metrics_count}/{total_metrics_count}"
                    )
                    
                                        # Financial Health Classification

                    minimum_data_coverage = 80

                    if data_coverage >= minimum_data_coverage:

                        if overall_score >= 70:

                            financial_health_status = "Strong"

                        elif overall_score >= 50:

                            financial_health_status = "Moderate"

                        else:

                            financial_health_status = "Weak"

                    else:

                        financial_health_status = "Insufficient Data"

                    st.subheader("Financial Health Classification")

                    st.metric(
                        "Company Financial Health",
                        financial_health_status
                    )

                    if data_coverage < minimum_data_coverage:

                        st.warning(
                            "Financial health classification is withheld "
                            "because metric data coverage is below 80%."
                        )
                    
                    # Financial Health Insights

                    st.subheader("Financial Health Insights")

                    available_categories = {
                        category: score
                        for category, score in category_scores.items()
                        if score is not None
                    }

                    if available_categories:

                        strongest_category = max(
                            available_categories,
                            key=available_categories.get
                        )

                        weakest_category = min(
                            available_categories,
                            key=available_categories.get
                        )

                        st.markdown(
                            f"**Strongest Area:** {strongest_category} "
                            f"({category_scores[strongest_category]:.2f}/100)"
                        )

                        st.markdown(
                            f"**Area Requiring Attention:** {weakest_category} "
                            f"({category_scores[weakest_category]:.2f}/100)"
                        )

                    else:

                        st.warning(
                            "Insufficient category data to generate financial health insights."
                        )

                    if data_coverage >= minimum_data_coverage:

                        st.markdown(
                            f"**Overall Assessment:** The company has "
                            f"{financial_health_status.lower()} financial health "
                            f"with an overall score of {overall_score:.2f}/100."
                        )

                    else:

                        st.markdown(
                            f"**Overall Assessment:** Classification withheld "
                            f"due to insufficient metric data coverage. "
                            f"The provisional score is {overall_score:.2f}/100."
                        )
                    
                    # Metric-Level Strengths and Weaknesses

                    st.subheader("Metric-Level Assessment")

                    metric_display_names = {

                        "revenue_growth": "Revenue Growth",
                        "net_profit_margin": "Net Profit Margin",
                        "ebit_margin": "EBIT Margin",
                        "roe": "Return on Equity (ROE)",
                        "roce": "Return on Capital Employed (ROCE)",
                        "current_ratio": "Current Ratio",
                        "quick_ratio": "Quick Ratio",
                        "cash_ratio": "Cash Ratio",
                        "operating_cash_flow_ratio": "Operating Cash Flow Ratio",
                        "debt_to_equity": "Debt-to-Equity",
                        "interest_coverage": "Interest Coverage",
                        "operating_cash_flow_margin": "Operating Cash Flow Margin",
                        "fcf_margin": "Free Cash Flow Margin"
                    }

                    strong_metrics = [
                        metric
                        for metric, score in metric_scores.items()
                        if score is not None and score >= 75
                    ]

                    weak_metrics = [
                        metric
                        for metric, score in metric_scores.items()
                        if score is not None and score <= 25
                    ]

                    st.markdown("**Higher-Scoring Metrics (75 or above)**")

                    if strong_metrics:

                        for metric in strong_metrics:

                            st.success(
                                f"{metric_display_names[metric]}: "
                                f"{metric_scores[metric]}/100"
                            )

                    else:

                        st.info("No metrics currently meet this threshold.")

                    st.markdown("**Lower-Scoring Metrics (25 or below)**")

                    if weak_metrics:

                        for metric in weak_metrics:

                            st.warning(
                                f"{metric_display_names[metric]}: "
                                f"{metric_scores[metric]}/100"
                            )

                    else:

                        st.info("No metrics currently meet this threshold.")
                    
                    # Financial Metric Explanation Guide

                    st.divider()

                    st.subheader("Financial Metric Explanation Guide")

                    metric_explanations = {

                        "revenue_growth": (
                            "Measures how quickly the company's revenue "
                            "is increasing or decreasing over time. "
                            "Consistent growth can indicate business expansion."
                        ),

                        "net_profit_margin": (
                            "Measures the percentage of revenue remaining "
                            "as net profit after expenses and taxes. "
                            "Higher margins can indicate better profitability."
                        ),

                        "ebit_margin": (
                            "Measures operating profitability before interest "
                            "and taxes relative to revenue."
                        ),

                        "roe": (
                            "Measures how effectively the company generates "
                            "profit using shareholders' equity."
                        ),

                        "roce": (
                            "Measures how efficiently the company generates "
                            "operating profit from the capital employed."
                        ),

                        "current_ratio": (
                            "Compares current assets with current liabilities "
                            "to assess short-term liquidity."
                        ),

                        "quick_ratio": (
                            "Measures the ability to meet short-term liabilities "
                            "using relatively liquid current assets."
                        ),

                        "cash_ratio": (
                            "Measures the company's ability to meet current "
                            "liabilities using cash and short-term investments."
                        ),

                        "operating_cash_flow_ratio": (
                            "Compares operating cash flow with current "
                            "liabilities to assess cash-based liquidity."
                        ),

                        "debt_to_equity": (
                            "Compares total debt with shareholders' equity "
                            "to assess financial leverage."
                        ),

                        "interest_coverage": (
                            "Measures how many times operating earnings "
                            "can cover interest expenses."
                        ),

                        "operating_cash_flow_margin": (
                            "Measures the percentage of revenue converted "
                            "into cash from operating activities."
                        ),

                        "fcf_margin": (
                            "Measures free cash flow as a percentage of revenue "
                            "after capital expenditure."
                        )
                    }

                    for metric, explanation in metric_explanations.items():

                        with st.expander(
                            metric_display_names[metric]
                        ):

                            st.write(explanation)

                            if metric in metric_scores:
                                st.write(
                                    f"Score: "
                                    f"{metric_scores[metric]}/100"
                                )

                else:

                    st.warning(
                        "Overall Financial Health Score "
                        "cannot be calculated because all metrics are unavailable."
                    )

        
        except Exception as e:
            st.error(f"Unable to fetch financial data: {e}")
