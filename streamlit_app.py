from pathlib import Path
import math

import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import streamlit as st

APP_TITLE = "Global Cooler CAPEX Optimizer"
LOGO_PATH = Path("assets/abi_logo.png")

ZONES = ["MAZ", "LAS", "North America", "Europe", "Africa", "APAC"]

COUNTRIES_BY_ZONE = {
    "MAZ": [
        "Mexico",
        "Colombia",
        "Peru",
        "Ecuador",
        "Dominican Republic",
        "Guatemala",
        "Costa Rica",
        "Panama",
        "El Salvador",
        "Honduras",
        "Nicaragua",
    ],
    "LAS": ["Brazil", "Argentina", "Chile", "Paraguay", "Uruguay", "Bolivia"],
    "North America": ["United States", "Canada"],
    "Europe": ["United Kingdom", "Germany", "Spain", "France", "Belgium", "Netherlands", "Italy"],
    "Africa": ["South Africa", "Nigeria", "Tanzania", "Mozambique", "Uganda", "Zambia"],
    "APAC": ["China", "South Korea", "India", "Vietnam", "Australia"],
}

REQUIRED_COLUMNS = [
    "Zone",
    "Country",
    "Cooler Coverage %",
    "Cold Availability %",
    "Numeric Distribution %",
    "Zero Sales Outlets %",
    "Market Share %",
    "Annual Volume (HL)",
    "Volume Growth %",
    "Revenue Growth %",
    "Strategic Priority Score",
    "Cost per Cooler (USD)",
    "Maintenance Cost per Cooler per Year (USD)",
    "Incremental Volume per Cooler (HL)",
    "Net Revenue per HL (USD)",
    "EBITDA per HL (USD)",
    "Expected ROI %",
    "Expected Payback (Months)",
    "Historical Impairment %",
    "Cooler Loss/Theft %",
    "Outlet Churn %",
    "Execution Readiness Score",
    "Total Available Budget (USD)",
    "Maximum Number of Coolers Available",
    "Strategic Weight for Zone",
]

# These are only starting values for the input form.
# They are not hidden market data and are not used unless the user keeps them or edits them.
DEFAULT_PROJECT = {
    "Zone": "MAZ",
    "Country": "Peru",
    "Cooler Coverage %": 35.0,
    "Cold Availability %": 50.0,
    "Numeric Distribution %": 60.0,
    "Zero Sales Outlets %": 24.0,
    "Market Share %": 36.0,
    "Annual Volume (HL)": 4_100_000,
    "Volume Growth %": 6.2,
    "Revenue Growth %": 8.6,
    "Strategic Priority Score": 5,
    "Cost per Cooler (USD)": 560.0,
    "Maintenance Cost per Cooler per Year (USD)": 80.0,
    "Incremental Volume per Cooler (HL)": 37.0,
    "Net Revenue per HL (USD)": 49.0,
    "EBITDA per HL (USD)": 20.0,
    "Expected ROI %": 46.0,
    "Expected Payback (Months)": 15.0,
    "Historical Impairment %": 12.0,
    "Cooler Loss/Theft %": 7.0,
    "Outlet Churn %": 9.0,
    "Execution Readiness Score": 4,
    "Total Available Budget (USD)": 2_500_000.0,
    "Maximum Number of Coolers Available": 5_000,
    "Strategic Weight for Zone": 1.10,
}

st.set_page_config(
    page_title=APP_TITLE,
    page_icon="🍺",
    layout="wide",
    initial_sidebar_state="expanded",
)

st.markdown(
    """
    <style>
    :root {
        --navy:#071D49;
        --gold:#F7B500;
        --green:#118C4F;
        --yellow:#D6A700;
        --orange:#E9782D;
        --red:#C62828;
        --slate:#344054;
        --soft:#F6F8FB;
    }

    .block-container {
        padding-top: 1.1rem;
        padding-bottom: 2rem;
    }

    .hero {
        background:linear-gradient(135deg,#071D49 0%,#113B7A 70%,#F7B500 160%);
        color:white;
        padding:1.2rem 1.4rem;
        border-radius:18px;
        margin-bottom:1rem;
        box-shadow:0 10px 28px rgba(7,29,73,.18);
    }

    .hero h1 {
        margin:0;
        font-size:2rem;
        font-weight:850;
    }

    .hero p {
        margin:.45rem 0 0 0;
        color:rgba(255,255,255,.86);
    }

    .logo-box {
        border:1px dashed #F7B500;
        border-radius:16px;
        min-height:94px;
        display:flex;
        align-items:center;
        justify-content:center;
        text-align:center;
        font-weight:800;
        color:white;
        background:#071D49;
    }

    .source-box {
        background:#FFF8DF;
        border:1px solid #F7DC7A;
        border-left:6px solid #F7B500;
        color:#1D2939;
        border-radius:14px;
        padding:.85rem 1rem;
        margin-bottom:1rem;
    }

    .decision-card {
        border-radius:18px;
        padding:1.2rem;
        color:white;
        box-shadow:0 10px 26px rgba(16,24,40,.16);
        margin-bottom:1rem;
    }

    .decision-title {
        font-size:2rem;
        font-weight:900;
        margin:0;
    }

    .decision-subtitle {
        font-size:.95rem;
        opacity:.92;
        margin-top:.25rem;
    }

    .mini-card {
        background:#FFFFFF;
        border:1px solid #EAECF0;
        border-radius:16px;
        padding:1rem;
        box-shadow:0 4px 18px rgba(16,24,40,.06);
        height:100%;
    }

    .mini-label {
        color:#667085;
        font-size:.76rem;
        text-transform:uppercase;
        letter-spacing:.08em;
        font-weight:800;
        margin-bottom:.25rem;
    }

    .mini-value {
        color:#071D49;
        font-size:1.55rem;
        line-height:1.15;
        font-weight:850;
    }

    .mini-help {
        color:#667085;
        font-size:.82rem;
        margin-top:.2rem;
    }

    .insight {
        background:#F9FAFB;
        border-left:5px solid #F7B500;
        padding:1rem;
        border-radius:12px;
        color:#1D2939;
    }

    .muted {
        color:#667085;
        font-size:.86rem;
    }

    div[data-testid="stMetric"] {
        background:white;
        border:1px solid #EAECF0;
        border-radius:16px;
        padding:1rem;
        box-shadow:0 4px 18px rgba(16,24,40,.06);
    }
    </style>
    """,
    unsafe_allow_html=True,
)


# -----------------------------
# Basic helper functions
# -----------------------------
def clamp(value, low=0.0, high=100.0):
    try:
        return max(low, min(high, float(value)))
    except Exception:
        return low


def score_high_good(value, low, high):
    if high == low:
        return 50.0
    return clamp((float(value) - low) / (high - low) * 100.0)


def score_low_good(value, low, high):
    if high == low:
        return 50.0
    return clamp((high - float(value)) / (high - low) * 100.0)


def weighted_average(component_scores, weights):
    total_weight = sum(weights.values())
    if total_weight == 0:
        return 0.0
    return sum(component_scores[k] * weights[k] for k in weights) / total_weight


def fmt_money(value):
    value = float(value or 0)

    if abs(value) >= 1_000_000:
        return f"USD {value / 1_000_000:,.1f}M"

    if abs(value) >= 1_000:
        return f"USD {value / 1_000:,.0f}k"

    return f"USD {value:,.0f}"


def fmt_num(value):
    return f"{float(value or 0):,.0f}"


# -----------------------------
# Recommendation logic
# -----------------------------
def get_recommendation(final_score):
    if final_score >= 80:
        return {
            "label": "GO - INVEST",
            "band": "Green",
            "color": "#118C4F",
            "min_allocation": 0.80,
            "max_allocation": 1.00,
            "message": "Prioritize scaled deployment, subject to outlet-level validation.",
        }

    if final_score >= 65:
        return {
            "label": "SELECTIVE INVEST",
            "band": "Yellow",
            "color": "#D6A700",
            "min_allocation": 0.40,
            "max_allocation": 0.70,
            "message": "Invest selectively in the strongest outlets and monitor execution risk.",
        }

    if final_score >= 50:
        return {
            "label": "HOLD / REASSESS",
            "band": "Orange",
            "color": "#E9782D",
            "min_allocation": 0.00,
            "max_allocation": 0.25,
            "message": "Limit deployment to pilots until economics or risk improves.",
        }

    return {
        "label": "NO GO",
        "band": "Red",
        "color": "#C62828",
        "min_allocation": 0.00,
        "max_allocation": 0.00,
        "message": "Do not allocate incremental cooler CAPEX under current assumptions.",
    }


def allocation_factor(final_score):
    recommendation = get_recommendation(final_score)

    if recommendation["band"] == "Green":
        return clamp(0.80 + ((final_score - 80) / 20) * 0.20, 0.80, 1.00)

    if recommendation["band"] == "Yellow":
        return clamp(0.40 + ((final_score - 65) / 15) * 0.30, 0.40, 0.70)

    if recommendation["band"] == "Orange":
        return clamp(((final_score - 50) / 15) * 0.25, 0.00, 0.25)

    return 0.0


# -----------------------------
# Scoring engine
# -----------------------------
def calculate_project(row):
    row = dict(row)

    cooler_coverage_gap = 100 - float(row["Cooler Coverage %"])
    cold_availability_gap = 100 - float(row["Cold Availability %"])
    numeric_distribution_gap = 100 - float(row["Numeric Distribution %"])
    zero_sales_opportunity = float(row["Zero Sales Outlets %"])
    market_share_gap = max(0, 60 - float(row["Market Share %"]))

    opportunity_components = {
        "Cooler Coverage Gap": score_high_good(cooler_coverage_gap, 0, 75),
        "Cold Availability Gap": score_high_good(cold_availability_gap, 0, 60),
        "Numeric Distribution Gap": score_high_good(numeric_distribution_gap, 0, 65),
        "Zero Sales Opportunity": score_high_good(zero_sales_opportunity, 0, 40),
        "Market Share Gap": score_high_good(market_share_gap, 0, 45),
        "Volume Growth": score_high_good(float(row["Volume Growth %"]), -10, 15),
        "Revenue Growth": score_high_good(float(row["Revenue Growth %"]), -5, 20),
        "Strategic Priority": score_high_good(float(row["Strategic Priority Score"]), 1, 5),
    }

    opportunity_weights = {
        "Cooler Coverage Gap": 20,
        "Cold Availability Gap": 15,
        "Numeric Distribution Gap": 15,
        "Zero Sales Opportunity": 15,
        "Market Share Gap": 10,
        "Volume Growth": 10,
        "Revenue Growth": 10,
        "Strategic Priority": 5,
    }

    opportunity_score = weighted_average(opportunity_components, opportunity_weights)

    incremental_hl_per_cooler = float(row["Incremental Volume per Cooler (HL)"])
    net_revenue_per_hl = float(row["Net Revenue per HL (USD)"])
    ebitda_per_hl = float(row["EBITDA per HL (USD)"])
    cost_per_cooler = max(float(row["Cost per Cooler (USD)"]), 1)
    maintenance_per_cooler = float(row["Maintenance Cost per Cooler per Year (USD)"])

    incremental_revenue_per_cooler = incremental_hl_per_cooler * net_revenue_per_hl
    gross_ebitda_per_cooler = incremental_hl_per_cooler * ebitda_per_hl
    net_ebitda_per_cooler = gross_ebitda_per_cooler - maintenance_per_cooler

    calculated_roi = (
        net_ebitda_per_cooler / cost_per_cooler * 100
        if cost_per_cooler > 0
        else 0
    )

    calculated_payback = (
        cost_per_cooler / max(net_ebitda_per_cooler / 12, 1)
        if net_ebitda_per_cooler > 0
        else 60
    )

    blended_payback = 0.6 * calculated_payback + 0.4 * float(row["Expected Payback (Months)"])

    return_components = {
        "Incremental Volume": score_high_good(incremental_hl_per_cooler, 5, 80),
        "Incremental Revenue": score_high_good(incremental_revenue_per_cooler, 250, 5_500),
        "Incremental EBITDA": score_high_good(net_ebitda_per_cooler, 50, 2_000),
        "Cost per Cooler": score_low_good(cost_per_cooler, 250, 1_500),
        "Maintenance Cost": score_low_good(maintenance_per_cooler, 20, 350),
        "Expected ROI": score_high_good(float(row["Expected ROI %"]), 0, 80),
        "Calculated ROI": score_high_good(calculated_roi, 0, 80),
        "Expected Payback": score_low_good(float(row["Expected Payback (Months)"]), 6, 36),
        "Calculated Payback": score_low_good(calculated_payback, 6, 36),
    }

    return_weights = {
        "Incremental Volume": 15,
        "Incremental Revenue": 15,
        "Incremental EBITDA": 15,
        "Cost per Cooler": 10,
        "Maintenance Cost": 10,
        "Expected ROI": 15,
        "Calculated ROI": 10,
        "Expected Payback": 5,
        "Calculated Payback": 5,
    }

    return_score = weighted_average(return_components, return_weights)

    risk_components = {
        "Historical Impairment": score_high_good(float(row["Historical Impairment %"]), 0, 30),
        "Cooler Loss/Theft": score_high_good(float(row["Cooler Loss/Theft %"]), 0, 25),
        "Outlet Churn": score_high_good(float(row["Outlet Churn %"]), 0, 40),
        "Execution Readiness Risk": score_low_good(float(row["Execution Readiness Score"]), 1, 5),
        "Payback Risk": score_high_good(blended_payback, 6, 36),
    }

    risk_weights = {
        "Historical Impairment": 25,
        "Cooler Loss/Theft": 20,
        "Outlet Churn": 20,
        "Execution Readiness Risk": 20,
        "Payback Risk": 15,
    }

    risk_score = weighted_average(risk_components, risk_weights)

    raw_score = (opportunity_score * 0.40) + (return_score * 0.40) - (risk_score * 0.20)

    # The user-requested formula creates a raw range of roughly -20 to +80.
    # Adding 20 normalizes it back to a 0 to 100 leadership-friendly score.
    final_score = clamp(raw_score + 20)

    recommendation = get_recommendation(final_score)
    factor = allocation_factor(final_score)

    total_budget = max(float(row["Total Available Budget (USD)"]), 0)
    max_coolers_available = max(int(row["Maximum Number of Coolers Available"]), 0)
    max_coolers_by_budget = math.floor(total_budget / cost_per_cooler)
    feasible_coolers = min(max_coolers_available, max_coolers_by_budget)

    strategic_weight = clamp(float(row["Strategic Weight for Zone"]), 0.5, 1.5)
    opportunity_need_multiplier = clamp(0.75 + (opportunity_score / 100) * 0.50, 0.75, 1.25)

    recommended_coolers = int(
        min(
            feasible_coolers,
            math.floor(feasible_coolers * factor * strategic_weight * opportunity_need_multiplier),
        )
    )

    recommended_capex = recommended_coolers * cost_per_cooler
    expected_volume = recommended_coolers * incremental_hl_per_cooler
    expected_revenue = expected_volume * net_revenue_per_hl
    expected_gross_ebitda = expected_volume * ebitda_per_hl
    expected_maintenance = recommended_coolers * maintenance_per_cooler
    expected_net_ebitda = expected_gross_ebitda - expected_maintenance

    estimated_roi = (
        expected_net_ebitda / recommended_capex * 100
        if recommended_capex > 0
        else 0
    )

    expected_payback = (
        recommended_capex / max(expected_net_ebitda / 12, 1)
        if expected_net_ebitda > 0 and recommended_capex > 0
        else 0
    )

    confidence_score = clamp(
        final_score * 0.45
        + (100 - risk_score) * 0.25
        + score_high_good(float(row["Execution Readiness Score"]), 1, 5) * 0.20
        + score_high_good(float(row["Strategic Priority Score"]), 1, 5) * 0.10
    )

    return {
        "Opportunity Score": round(opportunity_score, 1),
        "Return Score": round(return_score, 1),
        "Risk Score": round(risk_score, 1),
        "Raw Score Before Normalization": round(raw_score, 1),
        "Final Investment Score": round(final_score, 1),
        "Recommendation": recommendation["label"],
        "Recommendation Band": recommendation["band"],
        "Recommendation Color": recommendation["color"],
        "Recommended CAPEX": round(recommended_capex, 0),
        "Recommended Coolers": recommended_coolers,
        "Expected Incremental Volume": round(expected_volume, 0),
        "Expected Incremental Revenue": round(expected_revenue, 0),
        "Expected Incremental EBITDA": round(expected_net_ebitda, 0),
        "Expected Payback": round(expected_payback, 1),
        "Estimated ROI": round(estimated_roi, 1),
        "Confidence Score": round(confidence_score, 1),
        "Feasible Coolers": feasible_coolers,
        "Allocation Factor": round(factor, 3),
        "Calculated ROI per Cooler": round(calculated_roi, 1),
        "Calculated Payback per Cooler": round(calculated_payback, 1),
        "Blended Payback": round(blended_payback, 1),
        "Opportunity Components": opportunity_components,
        "Return Components": return_components,
        "Risk Components": risk_components,
        "Opportunity Weights": opportunity_weights,
        "Return Weights": return_weights,
        "Risk Weights": risk_weights,
    }


def missing(value):
    return pd.isna(value) or str(value).strip() == "" or str(value).strip().lower() == "nan"


def enrich_portfolio(df):
    if df is None or df.empty:
        return pd.DataFrame()

    rows = []

    for _, row in df.iterrows():
        if missing(row.get("Country", "")):
            continue

        clean = {}

        for column in REQUIRED_COLUMNS:
            value = row.get(column, DEFAULT_PROJECT[column])
            clean[column] = DEFAULT_PROJECT[column] if missing(value) else value

        if clean["Zone"] not in ZONES:
            clean["Zone"] = DEFAULT_PROJECT["Zone"]

        result = calculate_project(clean)
        flat_result = {k: v for k, v in result.items() if not isinstance(v, dict)}
        rows.append({**clean, **flat_result})

    return pd.DataFrame(rows)


def allocate_global_budget(scored_df, global_budget):
    if scored_df.empty:
        return scored_df

    df = scored_df.copy()

    df["Demand CAPEX"] = df["Total Available Budget (USD)"].clip(lower=0)

    df["Allocation Weight"] = (
        (df["Final Investment Score"].clip(lower=50) - 50)
        * (df["Estimated ROI"].clip(lower=1) / 100)
        * ((100 - df["Risk Score"]).clip(lower=1) / 100)
        * df["Strategic Weight for Zone"].clip(lower=0.5, upper=1.5)
    )

    df.loc[df["Recommendation"] == "NO GO", "Allocation Weight"] = 0
    df["Global Budget Allocation"] = 0.0

    remaining = float(global_budget)
    active = df.index[df["Allocation Weight"] > 0].tolist()

    for _ in range(10):
        if remaining <= 1 or not active:
            break

        total_weight = df.loc[active, "Allocation Weight"].sum()

        if total_weight <= 0:
            break

        proposed = remaining * df.loc[active, "Allocation Weight"] / total_weight
        capped_any = False

        for idx, amount in proposed.items():
            cap_remaining = max(
                df.at[idx, "Demand CAPEX"] - df.at[idx, "Global Budget Allocation"],
                0,
            )

            if amount >= cap_remaining:
                df.at[idx, "Global Budget Allocation"] += cap_remaining
                remaining -= cap_remaining
                active.remove(idx)
                capped_any = True

        if not capped_any:
            for idx, amount in proposed.items():
                df.at[idx, "Global Budget Allocation"] += amount

            remaining = 0
            break

    df["Global Budget Allocation %"] = (
        df["Global Budget Allocation"] / max(float(global_budget), 1) * 100
    )

    df["Global Cooler Allocation"] = (
        df["Global Budget Allocation"] / df["Cost per Cooler (USD)"].clip(lower=1)
    ).apply(math.floor).astype(int)

    return df


def executive_summary(project, result):
    country = project["Country"]
    zone = project["Zone"]
    recommendation = result["Recommendation"]

    reasons = []

    if result["Opportunity Score"] >= 75:
        reasons.append(
            "opportunity is high, driven by material cooler coverage, cold availability or distribution gaps"
        )
    elif result["Opportunity Score"] >= 60:
        reasons.append(
            "opportunity is moderate and should be targeted to the most attractive outlets"
        )
    else:
        reasons.append("opportunity is limited under the current market assumptions")

    if result["Return Score"] >= 75:
        reasons.append(
            "returns are strong, supported by attractive volume uplift and EBITDA per HL"
        )
    elif result["Return Score"] >= 60:
        reasons.append("returns are acceptable but sensitive to productivity and payback")
    else:
        reasons.append("returns are below preferred thresholds")

    if result["Risk Score"] >= 60:
        reasons.append("risk is elevated and requires stronger controls before scaling")
    elif result["Risk Score"] >= 40:
        reasons.append(
            "risk is manageable with governance over impairment, theft and outlet churn"
        )
    else:
        reasons.append("risk appears contained")

    action_by_recommendation = {
        "GO - INVEST": "scale deployment, prioritizing high-volume outlets and regions with lower cold availability",
        "SELECTIVE INVEST": "deploy selectively into the highest-return outlets with tight monitoring",
        "HOLD / REASSESS": "run a small pilot and improve the weak KPIs before committing material CAPEX",
        "NO GO": "withhold CAPEX until economics or risk materially improves",
    }

    action = action_by_recommendation[recommendation]

    return (
        f"{country} in {zone} receives a {recommendation} recommendation because "
        + "; ".join(reasons)
        + f". The model recommends to {action}. Recommended investment is "
        f"{fmt_money(result['Recommended CAPEX'])}, equivalent to "
        f"{fmt_num(result['Recommended Coolers'])} coolers, expected to generate "
        f"{fmt_money(result['Expected Incremental EBITDA'])} of incremental EBITDA "
        f"with an estimated payback of {result['Expected Payback']:.1f} months."
    )


# -----------------------------
# UI helpers
# -----------------------------
def header():
    col_logo, col_title = st.columns([1, 5])

    with col_logo:
        if LOGO_PATH.exists():
            st.image(str(LOGO_PATH), use_container_width=True)
        else:
            st.markdown(
                '<div class="logo-box">ABI LOGO<br/>assets/abi_logo.png</div>',
                unsafe_allow_html=True,
            )

    with col_title:
        st.markdown(
            f"""
            <div class="hero">
                <h1>{APP_TITLE}</h1>
                <p>User-input driven decision-support tool for evaluating cooler CAPEX projects using Opportunity, Return and Risk.</p>
            </div>
            """,
            unsafe_allow_html=True,
        )

    st.markdown(
        """
        <div class="source-box">
            <b>Data source:</b> this app does not rely on hidden country data.
            The recommendation is calculated from the user-entered CAPEX project assumptions.
            Global and Zone views are based only on countries manually added to the Portfolio Simulator.
        </div>
        """,
        unsafe_allow_html=True,
    )


def decision_card(result):
    st.markdown(
        f"""
        <div class="decision-card" style="background:{result['Recommendation Color']};">
            <p class="decision-title">{result['Recommendation']}</p>
            <div class="decision-subtitle">
                Investment Score: {result['Final Investment Score']:.1f}/100 |
                Confidence: {result['Confidence Score']:.1f}%
            </div>
            <div class="decision-subtitle">
                Opportunity {result['Opportunity Score']:.1f} |
                Return {result['Return Score']:.1f} |
                Risk {result['Risk Score']:.1f}
            </div>
        </div>
        """,
        unsafe_allow_html=True,
    )


def score_gauge(value, title, color="#071D49"):
    fig = go.Figure(
        go.Indicator(
            mode="gauge+number",
            value=value,
            number={"suffix": "/100", "font": {"size": 28}},
            title={"text": title, "font": {"size": 15}},
            gauge={
                "axis": {"range": [0, 100]},
                "bar": {"color": color},
                "bgcolor": "white",
                "bordercolor": "#EAECF0",
                "steps": [
                    {"range": [0, 50], "color": "#FDECEC"},
                    {"range": [50, 65], "color": "#FFF1E8"},
                    {"range": [65, 80], "color": "#FFF7D6"},
                    {"range": [80, 100], "color": "#E7F6EF"},
                ],
            },
        )
    )

    fig.update_layout(
        height=260,
        margin=dict(l=10, r=10, t=45, b=10),
        paper_bgcolor="rgba(0,0,0,0)",
    )

    return fig


def project_input_panel(defaults, prefix="project"):
    project = {}

    with st.expander("1. Market Information", expanded=True):
        c1, c2 = st.columns(2)

        with c1:
            project["Zone"] = st.selectbox(
                "Zone",
                ZONES,
                index=ZONES.index(defaults.get("Zone", "MAZ")),
                key=f"{prefix}_zone",
            )

        with c2:
            country_options = COUNTRIES_BY_ZONE.get(project["Zone"], []) + ["Other"]
            default_country = defaults.get("Country", country_options[0])

            if default_country in country_options:
                country_index = country_options.index(default_country)
            else:
                country_index = len(country_options) - 1

            selected_country = st.selectbox(
                "Country",
                country_options,
                index=country_index,
                key=f"{prefix}_country_select",
            )

            if selected_country == "Other":
                project["Country"] = st.text_input(
                    "Enter country",
                    value=default_country if default_country not in country_options else "",
                    key=f"{prefix}_country_other",
                )
            else:
                project["Country"] = selected_country

    with st.expander("2. Opportunity KPIs", expanded=True):
        c1, c2, c3 = st.columns(3)

        with c1:
            project["Cooler Coverage %"] = st.number_input(
                "Cooler Coverage %",
                0.0,
                100.0,
                float(defaults["Cooler Coverage %"]),
                1.0,
                key=f"{prefix}_coverage",
            )
            project["Cold Availability %"] = st.number_input(
                "Cold Availability %",
                0.0,
                100.0,
                float(defaults["Cold Availability %"]),
                1.0,
                key=f"{prefix}_cold",
            )
            project["Numeric Distribution %"] = st.number_input(
                "Numeric Distribution %",
                0.0,
                100.0,
                float(defaults["Numeric Distribution %"]),
                1.0,
                key=f"{prefix}_distribution",
            )

        with c2:
            project["Zero Sales Outlets %"] = st.number_input(
                "Zero Sales Outlets %",
                0.0,
                100.0,
                float(defaults["Zero Sales Outlets %"]),
                1.0,
                key=f"{prefix}_zero",
            )
            project["Market Share %"] = st.number_input(
                "Market Share %",
                0.0,
                100.0,
                float(defaults["Market Share %"]),
                1.0,
                key=f"{prefix}_share",
            )
            project["Annual Volume (HL)"] = st.number_input(
                "Annual Volume (HL)",
                0,
                500_000_000,
                int(defaults["Annual Volume (HL)"]),
                10_000,
                key=f"{prefix}_volume",
            )

        with c3:
            project["Volume Growth %"] = st.number_input(
                "Volume Growth %",
                -50.0,
                100.0,
                float(defaults["Volume Growth %"]),
                0.1,
                key=f"{prefix}_vol_growth",
            )
            project["Revenue Growth %"] = st.number_input(
                "Revenue Growth %",
                -50.0,
                100.0,
                float(defaults["Revenue Growth %"]),
                0.1,
                key=f"{prefix}_rev_growth",
            )
            project["Strategic Priority Score"] = st.slider(
                "Strategic Priority Score (1-5)",
                1,
                5,
                int(defaults["Strategic Priority Score"]),
                key=f"{prefix}_priority",
            )

    with st.expander("3. Return KPIs", expanded=True):
        c1, c2, c3 = st.columns(3)

        with c1:
            project["Cost per Cooler (USD)"] = st.number_input(
                "Cost per Cooler (USD)",
                1.0,
                10_000.0,
                float(defaults["Cost per Cooler (USD)"]),
                10.0,
                key=f"{prefix}_cost",
            )
            project["Maintenance Cost per Cooler per Year (USD)"] = st.number_input(
                "Maintenance Cost per Cooler per Year (USD)",
                0.0,
                5_000.0,
                float(defaults["Maintenance Cost per Cooler per Year (USD)"]),
                5.0,
                key=f"{prefix}_maintenance",
            )
            project["Incremental Volume per Cooler (HL)"] = st.number_input(
                "Incremental Volume per Cooler (HL)",
                0.0,
                500.0,
                float(defaults["Incremental Volume per Cooler (HL)"]),
                1.0,
                key=f"{prefix}_incremental_volume",
            )

        with c2:
            project["Net Revenue per HL (USD)"] = st.number_input(
                "Net Revenue per HL (USD)",
                0.0,
                1_000.0,
                float(defaults["Net Revenue per HL (USD)"]),
                1.0,
                key=f"{prefix}_net_revenue",
            )
            project["EBITDA per HL (USD)"] = st.number_input(
                "EBITDA per HL (USD)",
                0.0,
                1_000.0,
                float(defaults["EBITDA per HL (USD)"]),
                1.0,
                key=f"{prefix}_ebitda",
            )
            project["Expected ROI %"] = st.number_input(
                "Expected ROI %",
                -100.0,
                500.0,
                float(defaults["Expected ROI %"]),
                1.0,
                key=f"{prefix}_expected_roi",
            )

        with c3:
            project["Expected Payback (Months)"] = st.number_input(
                "Expected Payback (Months)",
                1.0,
                120.0,
                float(defaults["Expected Payback (Months)"]),
                1.0,
                key=f"{prefix}_payback",
            )
            st.info(
                "The app also calculates ROI and payback from unit economics, then blends them with your entered assumptions."
            )

    with st.expander("4. Risk KPIs", expanded=True):
        c1, c2, c3, c4 = st.columns(4)

        with c1:
            project["Historical Impairment %"] = st.number_input(
                "Historical Impairment %",
                0.0,
                100.0,
                float(defaults["Historical Impairment %"]),
                1.0,
                key=f"{prefix}_impairment",
            )

        with c2:
            project["Cooler Loss/Theft %"] = st.number_input(
                "Cooler Loss/Theft %",
                0.0,
                100.0,
                float(defaults["Cooler Loss/Theft %"]),
                1.0,
                key=f"{prefix}_theft",
            )

        with c3:
            project["Outlet Churn %"] = st.number_input(
                "Outlet Churn %",
                0.0,
                100.0,
                float(defaults["Outlet Churn %"]),
                1.0,
                key=f"{prefix}_churn",
            )

        with c4:
            project["Execution Readiness Score"] = st.slider(
                "Execution Readiness Score (1-5)",
                1,
                5,
                int(defaults["Execution Readiness Score"]),
                key=f"{prefix}_readiness",
            )

    with st.expander("5. Investment Constraints", expanded=True):
        c1, c2, c3 = st.columns(3)

        with c1:
            project["Total Available Budget (USD)"] = st.number_input(
                "Total Available Budget (USD)",
                0.0,
                1_000_000_000.0,
                float(defaults["Total Available Budget (USD)"]),
                50_000.0,
                key=f"{prefix}_budget",
            )

        with c2:
            project["Maximum Number of Coolers Available"] = st.number_input(
                "Maximum Number of Coolers Available",
                0,
                1_000_000,
                int(defaults["Maximum Number of Coolers Available"]),
                100,
                key=f"{prefix}_max_coolers",
            )

        with c3:
            project["Strategic Weight for Zone"] = st.number_input(
                "Strategic Weight for Zone",
                0.5,
                1.5,
                float(defaults["Strategic Weight for Zone"]),
                0.05,
                key=f"{prefix}_zone_weight",
            )

    return project


def components_chart(result, component_type="Opportunity"):
    components = result[f"{component_type} Components"]

    df = pd.DataFrame(
        {
            "Driver": list(components.keys()),
            "Score": [round(v, 1) for v in components.values()],
        }
    ).sort_values("Score", ascending=True)

    fig = px.bar(
        df,
        x="Score",
        y="Driver",
        orientation="h",
        text="Score",
        range_x=[0, 100],
    )

    fig.update_traces(textposition="outside")

    fig.update_layout(
        height=330,
        margin=dict(l=10, r=30, t=30, b=10),
        paper_bgcolor="rgba(0,0,0,0)",
        plot_bgcolor="rgba(0,0,0,0)",
    )

    return fig


def init_state():
    if "portfolio" not in st.session_state:
        st.session_state.portfolio = pd.DataFrame(columns=REQUIRED_COLUMNS)

    if "current_project" not in st.session_state:
        st.session_state.current_project = DEFAULT_PROJECT.copy()


# -----------------------------
# Views
# -----------------------------
def project_evaluator_view():
    st.subheader("Country / Project Simulation View")
    st.caption(
        "Enter the CAPEX project assumptions. The scoring and recommendation are recalculated immediately."
    )

    left, right = st.columns([1.15, 1])

    with left:
        project = project_input_panel(st.session_state.current_project, prefix="single")
        st.session_state.current_project = project

    result = calculate_project(project)

    with right:
        decision_card(result)

        c1, c2, c3 = st.columns(3)

        with c1:
            st.plotly_chart(
                score_gauge(result["Opportunity Score"], "Opportunity", "#071D49"),
                use_container_width=True,
            )

        with c2:
            st.plotly_chart(
                score_gauge(result["Return Score"], "Return", "#118C4F"),
                use_container_width=True,
            )

        with c3:
            st.plotly_chart(
                score_gauge(result["Risk Score"], "Risk", "#C62828"),
                use_container_width=True,
            )

        m1, m2, m3 = st.columns(3)
        m1.metric("Recommended CAPEX", fmt_money(result["Recommended CAPEX"]))
        m2.metric("Recommended Coolers", fmt_num(result["Recommended Coolers"]))
        m3.metric("Estimated ROI", f"{result['Estimated ROI']:.1f}%")

        m4, m5, m6 = st.columns(3)
        m4.metric("Incremental EBITDA", fmt_money(result["Expected Incremental EBITDA"]))
        m5.metric("Incremental Revenue", fmt_money(result["Expected Incremental Revenue"]))
        m6.metric("Payback", f"{result['Expected Payback']:.1f} months")

        st.markdown("#### AI Executive Recommendation")
        st.markdown(
            f'<div class="insight">{executive_summary(project, result)}</div>',
            unsafe_allow_html=True,
        )

        if st.button("Add / update this country in Portfolio", type="primary"):
            df = st.session_state.portfolio.copy()

            if not df.empty:
                df = df[
                    ~(
                        (df["Zone"] == project["Zone"])
                        & (df["Country"] == project["Country"])
                    )
                ]

            st.session_state.portfolio = pd.concat(
                [df, pd.DataFrame([project])],
                ignore_index=True,
            )[REQUIRED_COLUMNS]

            st.success(f"Added {project['Country']} to Portfolio Simulator.")

    st.markdown("### Driver breakdown")

    tab1, tab2, tab3 = st.tabs(
        ["Opportunity drivers", "Return drivers", "Risk drivers"]
    )

    with tab1:
        st.plotly_chart(
            components_chart(result, "Opportunity"),
            use_container_width=True,
        )

    with tab2:
        st.plotly_chart(
            components_chart(result, "Return"),
            use_container_width=True,
        )

    with tab3:
        st.plotly_chart(
            components_chart(result, "Risk"),
            use_container_width=True,
        )


def portfolio_view():
    st.subheader("Portfolio Simulator")
    st.caption(
        "Add countries, remove countries, edit KPIs directly in the table, then run the simulation."
    )

    st.markdown(
        "<span class='muted'>The table below is the portfolio data source. Nothing is hidden behind it.</span>",
        unsafe_allow_html=True,
    )

    c1, c2 = st.columns([1, 1])

    with c1:
        if st.button("Add current project row"):
            st.session_state.portfolio = pd.concat(
                [
                    st.session_state.portfolio,
                    pd.DataFrame([st.session_state.current_project]),
                ],
                ignore_index=True,
            )[REQUIRED_COLUMNS]

    with c2:
        if st.button("Clear portfolio"):
            st.session_state.portfolio = pd.DataFrame(columns=REQUIRED_COLUMNS)

    edited = st.data_editor(
        st.session_state.portfolio,
        num_rows="dynamic",
        use_container_width=True,
        height=420,
        column_config={
            "Zone": st.column_config.SelectboxColumn("Zone", options=ZONES),
            "Strategic Priority Score": st.column_config.NumberColumn(
                "Strategic Priority Score",
                min_value=1,
                max_value=5,
                step=1,
            ),
            "Execution Readiness Score": st.column_config.NumberColumn(
                "Execution Readiness Score",
                min_value=1,
                max_value=5,
                step=1,
            ),
        },
        key="portfolio_editor",
    )

    if edited.empty:
        st.session_state.portfolio = pd.DataFrame(columns=REQUIRED_COLUMNS)
    else:
        st.session_state.portfolio = edited[REQUIRED_COLUMNS]

    global_budget = st.number_input(
        "Total Global Budget for Allocation (USD)",
        0.0,
        10_000_000_000.0,
        20_000_000.0,
        500_000.0,
    )

    if st.button("RUN PORTFOLIO SIMULATION", type="primary"):
        st.session_state.run_portfolio = True

    if st.session_state.get("run_portfolio", False):
        scored = enrich_portfolio(st.session_state.portfolio)
        allocated = allocate_global_budget(scored, global_budget)
        show_portfolio_outputs(allocated)


def show_portfolio_outputs(df):
    if df.empty:
        st.warning("Add at least one country/project row to run the portfolio simulation.")
        return

    st.markdown("### Simulation outputs")

    k1, k2, k3, k4 = st.columns(4)
    k1.metric("Markets evaluated", len(df))
    k2.metric("Recommended CAPEX", fmt_money(df["Recommended CAPEX"].sum()))
    k3.metric("Global Budget Allocated", fmt_money(df["Global Budget Allocation"].sum()))
    k4.metric("Coolers allocated", fmt_num(df["Global Cooler Allocation"].sum()))

    output_cols = [
        "Zone",
        "Country",
        "Final Investment Score",
        "Recommendation",
        "Opportunity Score",
        "Return Score",
        "Risk Score",
        "Estimated ROI",
        "Recommended CAPEX",
        "Recommended Coolers",
        "Expected Incremental EBITDA",
        "Global Budget Allocation",
        "Global Budget Allocation %",
        "Global Cooler Allocation",
    ]

    st.dataframe(
        df[output_cols].sort_values("Final Investment Score", ascending=False),
        use_container_width=True,
        hide_index=True,
    )

    tab1, tab2, tab3, tab4, tab5 = st.tabs(
        [
            "Zone allocation",
            "Country ranking",
            "EBITDA ranking",
            "ROI ranking",
            "Scatter views",
        ]
    )

    with tab1:
        zone_df = (
            df.groupby("Zone", as_index=False)
            .agg(
                {
                    "Global Budget Allocation": "sum",
                    "Global Cooler Allocation": "sum",
                    "Expected Incremental EBITDA": "sum",
                    "Final Investment Score": "mean",
                }
            )
            .sort_values("Global Budget Allocation", ascending=False)
        )

        fig = px.bar(
            zone_df,
            x="Zone",
            y="Global Budget Allocation",
            text="Global Budget Allocation",
            title="Recommended CAPEX Allocation by Zone",
        )

        fig.update_traces(texttemplate="%{text:$,.0f}", textposition="outside")
        fig.update_layout(yaxis_title="USD", height=420)

        st.plotly_chart(fig, use_container_width=True)

    with tab2:
        fig = px.bar(
            df.sort_values("Final Investment Score", ascending=False),
            x="Country",
            y="Final Investment Score",
            color="Recommendation",
            title="Ranking by Investment Score",
            text="Final Investment Score",
        )

        fig.update_layout(height=420, yaxis_range=[0, 100])
        st.plotly_chart(fig, use_container_width=True)

    with tab3:
        fig = px.bar(
            df.sort_values("Expected Incremental EBITDA", ascending=False),
            x="Country",
            y="Expected Incremental EBITDA",
            color="Zone",
            title="Ranking by Incremental EBITDA",
            text="Expected Incremental EBITDA",
        )

        fig.update_traces(texttemplate="%{text:$,.0f}", textposition="outside")
        fig.update_layout(height=420)

        st.plotly_chart(fig, use_container_width=True)

    with tab4:
        fig = px.bar(
            df.sort_values("Estimated ROI", ascending=False),
            x="Country",
            y="Estimated ROI",
            color="Zone",
            title="Ranking by ROI",
            text="Estimated ROI",
        )

        fig.update_traces(texttemplate="%{text:.1f}%", textposition="outside")
        fig.update_layout(height=420)

        st.plotly_chart(fig, use_container_width=True)

    with tab5:
        c1, c2 = st.columns(2)

        with c1:
            fig = px.scatter(
                df,
                x="Risk Score",
                y="Opportunity Score",
                size="Recommended CAPEX",
                color="Recommendation",
                hover_name="Country",
                title="Opportunity vs Risk",
            )

            fig.update_layout(height=430)
            st.plotly_chart(fig, use_container_width=True)

        with c2:
            fig = px.scatter(
                df,
                x="Estimated ROI",
                y="Final Investment Score",
                size="Recommended CAPEX",
                color="Zone",
                hover_name="Country",
                title="ROI vs Investment Score",
            )

            fig.update_layout(height=430, yaxis_range=[0, 100])
            st.plotly_chart(fig, use_container_width=True)


def global_view():
    st.subheader("Global View")
    st.caption(
        "Global View uses only countries that you manually added to the Portfolio Simulator."
    )

    scored = enrich_portfolio(st.session_state.portfolio)

    if scored.empty:
        st.info(
            "No portfolio countries added yet. Go to Country / Project Simulation or Portfolio Simulator and add rows."
        )
        return

    global_budget = st.number_input(
        "Global Budget to allocate in this view (USD)",
        0.0,
        10_000_000_000.0,
        20_000_000.0,
        500_000.0,
        key="global_budget_view",
    )

    allocated = allocate_global_budget(scored, global_budget)
    show_portfolio_outputs(allocated)


def zone_view():
    st.subheader("Zone View")
    st.caption("Zone View is based only on countries manually added to the portfolio.")

    scored = enrich_portfolio(st.session_state.portfolio)

    if scored.empty:
        st.info(
            "No portfolio countries added yet. Add rows first in Country / Project Simulation or Portfolio Simulator."
        )
        return

    zone = st.selectbox("Select Zone", sorted(scored["Zone"].dropna().unique()))
    zone_df = scored[scored["Zone"] == zone].copy()

    st.dataframe(
        zone_df[
            [
                "Country",
                "Final Investment Score",
                "Recommendation",
                "Opportunity Score",
                "Return Score",
                "Risk Score",
                "Recommended CAPEX",
                "Recommended Coolers",
            ]
        ].sort_values("Final Investment Score", ascending=False),
        use_container_width=True,
        hide_index=True,
    )

    fig = px.bar(
        zone_df.sort_values("Final Investment Score", ascending=False),
        x="Country",
        y="Final Investment Score",
        color="Recommendation",
        title=f"{zone} Country Ranking",
    )

    fig.update_layout(height=420, yaxis_range=[0, 100])
    st.plotly_chart(fig, use_container_width=True)


def what_if_view():
    st.subheader("What-If Simulator")
    st.caption(
        "Start from the current project assumptions, change selected KPIs, and see how the decision changes."
    )

    base = st.session_state.current_project.copy()
    scenario = base.copy()

    c1, c2 = st.columns(2)

    with c1:
        st.markdown("#### Baseline")
        base_result = calculate_project(base)
        decision_card(base_result)
        st.metric("Baseline Score", f"{base_result['Final Investment Score']:.1f}")
        st.metric("Baseline CAPEX", fmt_money(base_result["Recommended CAPEX"]))

    with c2:
        st.markdown("#### Scenario overrides")

        scenario["Cooler Coverage %"] = st.slider(
            "Cooler Coverage %",
            0.0,
            100.0,
            float(base["Cooler Coverage %"]),
            1.0,
        )

        scenario["Historical Impairment %"] = st.slider(
            "Historical Impairment %",
            0.0,
            50.0,
            float(base["Historical Impairment %"]),
            1.0,
        )

        scenario["Expected Payback (Months)"] = st.slider(
            "Expected Payback (Months)",
            1.0,
            60.0,
            float(base["Expected Payback (Months)"]),
            1.0,
        )

        scenario["Expected ROI %"] = st.slider(
            "Expected ROI %",
            -50.0,
            150.0,
            float(base["Expected ROI %"]),
            1.0,
        )

        scenario["Execution Readiness Score"] = st.slider(
            "Execution Readiness Score",
            1,
            5,
            int(base["Execution Readiness Score"]),
        )

        scenario["Incremental Volume per Cooler (HL)"] = st.slider(
            "Incremental Volume per Cooler (HL)",
            0.0,
            150.0,
            float(base["Incremental Volume per Cooler (HL)"]),
            1.0,
        )

        scenario_result = calculate_project(scenario)
        decision_card(scenario_result)

    delta_score = scenario_result["Final Investment Score"] - base_result["Final Investment Score"]
    delta_capex = scenario_result["Recommended CAPEX"] - base_result["Recommended CAPEX"]

    st.markdown("### What changed")

    d1, d2, d3, d4 = st.columns(4)

    d1.metric("Score change", f"{delta_score:+.1f}")

    if scenario_result["Recommendation"] != base_result["Recommendation"]:
        decision_delta = f"Changed from {base_result['Recommendation']}"
    else:
        decision_delta = "No change"

    d2.metric("Decision", scenario_result["Recommendation"], delta=decision_delta)
    d3.metric("CAPEX change", fmt_money(delta_capex))
    d4.metric(
        "Cooler change",
        f"{scenario_result['Recommended Coolers'] - base_result['Recommended Coolers']:+,.0f}",
    )

    compare = pd.DataFrame(
        {
            "Metric": [
                "Cooler Coverage %",
                "Historical Impairment %",
                "Expected Payback",
                "Expected ROI %",
                "Execution Readiness",
                "Investment Score",
                "Recommended CAPEX",
            ],
            "Baseline": [
                base["Cooler Coverage %"],
                base["Historical Impairment %"],
                base["Expected Payback (Months)"],
                base["Expected ROI %"],
                base["Execution Readiness Score"],
                base_result["Final Investment Score"],
                base_result["Recommended CAPEX"],
            ],
            "Scenario": [
                scenario["Cooler Coverage %"],
                scenario["Historical Impairment %"],
                scenario["Expected Payback (Months)"],
                scenario["Expected ROI %"],
                scenario["Execution Readiness Score"],
                scenario_result["Final Investment Score"],
                scenario_result["Recommended CAPEX"],
            ],
        }
    )

    compare["Change"] = compare["Scenario"] - compare["Baseline"]

    st.dataframe(compare, use_container_width=True, hide_index=True)


def methodology_view():
    st.subheader("Methodology")

    st.markdown(
        """
        This app evaluates cooler CAPEX projects using a transparent scoring framework.
        The user enters market, opportunity, return, risk and investment constraint assumptions.
        The app then calculates a recommendation dynamically.

        ### 1. Opportunity Score, 40% of decision

        Measures market growth potential and the size of the cold-drink opportunity.

        Inputs used:

        - Cooler Coverage Gap = 100% minus Cooler Coverage %
        - Cold Availability Gap = 100% minus Cold Availability %
        - Numeric Distribution Gap = 100% minus Numeric Distribution %
        - Zero Sales Outlets %
        - Market Share Gap versus a 60% benchmark
        - Volume Growth %
        - Revenue Growth %
        - Strategic Priority Score, 1 to 5

        ### 2. Return Score, 40% of decision

        Measures financial attractiveness.

        Inputs used:

        - Incremental Volume per Cooler
        - Incremental Revenue per Cooler = Incremental HL × Net Revenue per HL
        - Incremental EBITDA per Cooler = Incremental HL × EBITDA per HL minus Maintenance Cost
        - Cost per Cooler
        - Maintenance Cost
        - Expected ROI %
        - Calculated ROI from the unit economics
        - Expected Payback and calculated payback

        ### 3. Risk Score, 20% negative weighting

        Measures downside exposure. Higher risk reduces the final recommendation.

        Inputs used:

        - Historical Impairment %
        - Cooler Loss/Theft %
        - Outlet Churn %
        - Execution Readiness Score, where lower readiness creates higher risk
        - Payback Risk

        ### 4. Final Investment Score

        The model applies the requested structure:

        `Raw Score = Opportunity Score × 40% + Return Score × 40% - Risk Score × 20%`

        Because the raw score can range from approximately -20 to +80, the app normalizes it to 0 to 100:

        `Final Score = Raw Score + 20`

        ### 5. Recommendation Logic

        - Score ≥ 80: **GO - INVEST**
        - 65 ≤ Score < 80: **SELECTIVE INVEST**
        - 50 ≤ Score < 65: **HOLD / REASSESS**
        - Score < 50: **NO GO**

        ### 6. Investment Recommendation Engine

        The app calculates:

        - Recommended CAPEX
        - Recommended number of coolers
        - Expected incremental volume
        - Expected incremental revenue
        - Expected incremental EBITDA
        - Expected payback
        - Estimated ROI
        - Confidence score

        Allocation intensity follows the traffic-light decision:

        - GO: 80% to 100% of feasible investment
        - SELECTIVE: 40% to 70%
        - HOLD: 0% to 25% pilot deployment
        - NO GO: 0%

        ### 7. Portfolio Allocation

        In Portfolio Simulator, the user-entered countries are ranked and allocated a global budget based on:

        - Investment Score
        - Estimated ROI
        - Lower risk
        - Strategic Weight for Zone
        - Feasible country-level demand and budget constraints
        """
    )


# -----------------------------
# App entry point
# -----------------------------
init_state()
header()

nav = st.sidebar.radio(
    "Navigate",
    [
        "Country / Project Simulation",
        "Portfolio Simulator",
        "Global View",
        "Zone View",
        "What-If Simulator",
        "Methodology",
    ],
)

st.sidebar.markdown("---")
st.sidebar.caption("Build mode: GitHub + Streamlit Cloud")
st.sidebar.caption("Main file path: streamlit_app.py")

if nav == "Country / Project Simulation":
    project_evaluator_view()
elif nav == "Portfolio Simulator":
    portfolio_view()
elif nav == "Global View":
    global_view()
elif nav == "Zone View":
    zone_view()
elif nav == "What-If Simulator":
    what_if_view()
else:
    methodology_view()
