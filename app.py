import streamlit as st
import plotly.express as px
import pandas as pd

from data_fetch import (
    get_company_overview,
    get_financial_statements,
    get_price_history,
)
from ratio_analysis import calculate_all_ratios


st.set_page_config(
    page_title="Equity Research Dashboard",
    page_icon="📊",
    layout="wide",
)

st.title("📊 Equity Research Financial Analysis Dashboard")
st.write(
    "Analyze company financials, ratios, trends, compare companies, "
    "and generate rule-based investment insights."
)

# ============================================================
# COMPANY SEARCH
# ============================================================

st.sidebar.header("Company Search")

ticker = st.sidebar.text_input(
    "Primary company ticker",
    value="AAPL"
).strip().upper()

if not ticker:
    st.warning("Please enter a stock ticker.")
    st.stop()

try:
    overview = get_company_overview(ticker)
    statements = get_financial_statements(ticker)

    if not overview.get("name") or overview.get("name") == "N/A":
        st.error(f"Could not find company: {ticker}")
        st.stop()

except Exception as e:
    st.error(f"Unable to fetch data for {ticker}: {e}")
    st.stop()


# ============================================================
# COMPANY OVERVIEW
# ============================================================

st.subheader(f"{overview.get('name', ticker)} ({ticker})")

col1, col2, col3, col4 = st.columns(4)

col1.metric("Sector", overview.get("sector", "N/A"))
col2.metric("Industry", overview.get("industry", "N/A"))
col3.metric("Market Cap", f"{overview.get('market_cap', 'N/A'):,}" if isinstance(overview.get("market_cap"), (int, float)) else "N/A")
col4.metric("Current Price", overview.get("current_price", "N/A"))

st.divider()


# ============================================================
# PHASE 2 — RATIOS
# ============================================================

st.subheader("📌 Financial Ratios")

try:
    ratios = calculate_all_ratios(overview, statements)

    ratio_cols = st.columns(4)

    ratio_names = list(ratios.keys())

    for i, name in enumerate(ratio_names):
        data = ratios[name]
        label = data.get("label", "N/A")

        with ratio_cols[i % 4]:
            st.metric(name, label)

except Exception as e:
    st.warning(f"Could not calculate ratios: {e}")


# ============================================================
# PHASE 3 — CHARTS
# ============================================================

st.divider()
st.header("📈 Phase 3 — Financial Charts")


income_stmt = statements.get("income_statement")

if income_stmt is not None and not income_stmt.empty:

    # Convert columns to dates and sort chronologically
    income = income_stmt.copy()

    try:
        income.columns = pd.to_datetime(income.columns)
        income = income.sort_index(axis=1)
    except Exception:
        pass

    # --------------------------------------------------------
    # Revenue Trend
    # --------------------------------------------------------

    revenue_rows = [
        "Total Revenue",
        "Revenue",
    ]

    revenue_row = next(
        (row for row in revenue_rows if row in income.index),
        None
    )

    if revenue_row:
        revenue_data = income.loc[revenue_row].dropna()

        revenue_df = pd.DataFrame({
            "Year": revenue_data.index.astype(str),
            "Revenue": revenue_data.values
        })

        fig_revenue = px.line(
            revenue_df,
            x="Year",
            y="Revenue",
            markers=True,
            title=f"{ticker} Revenue Trend"
        )

        fig_revenue.update_layout(
            yaxis_title="Revenue",
            xaxis_title="Year"
        )

        st.plotly_chart(fig_revenue, use_container_width=True)
    else:
        st.info("Revenue data is not available.")

    # --------------------------------------------------------
    # Net Income Trend
    # --------------------------------------------------------

    income_rows = [
        "Net Income",
        "Net Income Common Stockholders",
    ]

    income_row = next(
        (row for row in income_rows if row in income.index),
        None
    )

    if income_row:
        net_income_data = income.loc[income_row].dropna()

        net_income_df = pd.DataFrame({
            "Year": net_income_data.index.astype(str),
            "Net Income": net_income_data.values
        })

        fig_income = px.line(
            net_income_df,
            x="Year",
            y="Net Income",
            markers=True,
            title=f"{ticker} Net Income Trend"
        )

        fig_income.update_layout(
            yaxis_title="Net Income",
            xaxis_title="Year"
        )

        st.plotly_chart(fig_income, use_container_width=True)
    else:
        st.info("Net income data is not available.")

# ------------------------------------------------------------
# Stock Price
# ------------------------------------------------------------

try:
    price_history = get_price_history(ticker, period="5y")

    if price_history is not None and not price_history.empty:

        price_df = price_history.reset_index()

        date_column = price_df.columns[0]

        fig_price = px.line(
            price_df,
            x=date_column,
            y="Close",
            title=f"{ticker} Stock Price — 5 Year Trend"
        )

        fig_price.update_layout(
            yaxis_title="Closing Price",
            xaxis_title="Date"
        )

        st.plotly_chart(fig_price, use_container_width=True)

    else:
        st.info("Stock price data is not available.")

except Exception as e:
    st.warning(f"Could not load stock price data: {e}")


# ============================================================
# PHASE 4 — COMPANY COMPARISON
# ============================================================

st.divider()
st.header("⚖️ Phase 4 — Company Comparison")

comparison_ticker = st.text_input(
    "Enter a second company ticker",
    value="MSFT"
).strip().upper()

if comparison_ticker:

    try:
        overview_2 = get_company_overview(comparison_ticker)
        statements_2 = get_financial_statements(comparison_ticker)

        ratios_1 = calculate_all_ratios(overview, statements)
        ratios_2 = calculate_all_ratios(overview_2, statements_2)

        comparison_rows = []

        ratio_order = [
            "ROE",
            "ROA",
            "P/E",
            "P/B",
            "Debt-to-Equity",
            "Current Ratio",
            "Net Profit Margin",
        ]

        for ratio_name in ratio_order:

            value_1 = ratios_1.get(ratio_name, {}).get("value")
            value_2 = ratios_2.get(ratio_name, {}).get("value")

            comparison_rows.append({
                "Metric": ratio_name,
                ticker: value_1,
                comparison_ticker: value_2,
            })

        comparison_df = pd.DataFrame(comparison_rows)

        st.subheader(
            f"{overview.get('name', ticker)} vs "
            f"{overview_2.get('name', comparison_ticker)}"
        )

        st.dataframe(
            comparison_df,
            use_container_width=True,
            hide_index=True
        )

    except Exception as e:
        st.warning(f"Could not compare companies: {e}")


# ============================================================
# PHASE 5 — INVESTMENT INSIGHTS
# ============================================================

st.divider()
st.header("💡 Phase 5 — Investment Insights")

try:

    insight_points = []

    roe = ratios.get("ROE", {}).get("value")
    roa = ratios.get("ROA", {}).get("value")
    pe = ratios.get("P/E", {}).get("value")
    pb = ratios.get("P/B", {}).get("value")
    de = ratios.get("Debt-to-Equity", {}).get("value")
    current = ratios.get("Current Ratio", {}).get("value")
    npm = ratios.get("Net Profit Margin", {}).get("value")

    score = 0

    # Profitability
    if roe is not None:
        if roe > 0.15:
            score += 1
            insight_points.append(
                "✅ Strong ROE indicates efficient use of shareholder capital."
            )
        else:
            insight_points.append(
                "⚠️ ROE is below the 15% benchmark."
            )

    if roa is not None:
        if roa > 0.05:
            score += 1
            insight_points.append(
                "✅ ROA indicates efficient use of company assets."
            )
        else:
            insight_points.append(
                "⚠️ ROA suggests weaker asset efficiency."
            )

    # Profit margin
    if npm is not None:
        if npm > 0.15:
            score += 1
            insight_points.append(
                "✅ Net profit margin is strong."
            )
        else:
            insight_points.append(
                "⚠️ Net profit margin is relatively low."
            )

    # Liquidity
    if current is not None:
        if current >= 1.5:
            score += 1
            insight_points.append(
                "✅ Current ratio indicates comfortable short-term liquidity."
            )
        elif current >= 1:
            insight_points.append(
                "🟡 Current ratio indicates adequate liquidity."
            )
        else:
            insight_points.append(
                "⚠️ Current ratio may indicate short-term liquidity pressure."
            )

    # Debt
    if de is not None:
        if de < 1:
            score += 1
            insight_points.append(
                "✅ Debt-to-equity indicates a relatively conservative capital structure."
            )
        else:
            insight_points.append(
                "⚠️ Debt-to-equity indicates higher reliance on debt financing."
            )

    # Valuation
    if pe is not None:
        if pe > 25:
            insight_points.append(
                "⚠️ P/E is relatively high, suggesting strong growth expectations."
            )
        elif pe > 15:
            insight_points.append(
                "🟡 P/E indicates moderate valuation relative to earnings."
            )
        else:
            score += 1
            insight_points.append(
                "✅ P/E is relatively low compared with the selected benchmark."
            )

    if pb is not None:
        if pb > 3:
            insight_points.append(
                "⚠️ P/B indicates a significant premium to book value."
            )
        elif pb >= 1:
            insight_points.append(
                "🟡 P/B indicates a reasonable premium to book value."
            )
        else:
            score += 1
            insight_points.append(
                "✅ P/B below 1 may indicate potential undervaluation."
            )

    # Overall rule-based conclusion
    if score >= 5:
        recommendation = "🟢 Positive Fundamental Outlook"
    elif score >= 3:
        recommendation = "🟡 Moderate / Mixed Outlook"
    else:
        recommendation = "🔴 Cautious Fundamental Outlook"

    st.subheader(recommendation)

    st.write(
        f"Rule-based score: **{score} / 7**"
    )

    for point in insight_points:
        st.write(point)

    st.caption(
        "Note: These are rule-based educational insights, not financial advice."
    )

except Exception as e:
    st.warning(f"Could not generate investment insights: {e}")