import math
from pathlib import Path

import numpy as np
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import streamlit as st

APP_TITLE = "Global Cooler CAPEX Optimizer"
LOGO_PATH = Path("assets/abi_logo.png")

st.set_page_config(
    page_title=APP_TITLE,
    page_icon="🍺",
    layout="wide",
    initial_sidebar_state="expanded",
)

# -----------------------------
# Styling
# -----------------------------
st.markdown(
    """
    <style>
        :root {
            --abi-navy: #071D49;
            --abi-gold: #F7B500;
            --abi-light-gold: #FFF3C4;
            --abi-slate: #344054;
            --abi-soft-bg: #F6F8FB;
            --abi-card: #FFFFFF;
            --abi-green: #118C4F;
            --abi-yellow: #F4C542;
            --abi-orange: #E9782D;
            --abi-red: #C62828;
        }
        .main > div {
            padding-top: 1.5rem;
        }
        .block-container {
            padding-top: 1.25rem;
            padding-bottom: 2rem;
        }
        .hero {
            background: linear-gradient(135deg, #071D49 0%, #113B7A 65%, #F7B500 160%);
            color: white;
            padding: 1.25rem 1.4rem;
            border-radius: 18px;
            margin-bottom: 1.25rem;
            box-shadow: 0 10px 30px rgba(7, 29, 73, 0.18);
        }
        .hero h1 {
            margin: 0;
            font-size: 2.0rem;
            line-height: 1.15;
            font-weight: 800;
        }
        .hero p {
            color: rgba(255,255,255,0.86);
            margin-top: 0.45rem;
            margin-bottom: 0;
            font-size: 1.0rem;
        }
        .abi-logo-box {
            border: 1px dashed rgba(255,255,255,0.5);
            border-radius: 14px;
            padding: 0.9rem;
            text-align: center;
            color: rgba(255,255,255,0.84);
            font-weight: 700;
            letter-spacing: 0.02em;
        }
        .kpi-card {
            background: var(--abi-card);
            padding: 1.05rem 1.05rem;
            border-radius: 16px;
            border: 1px solid #EAECF0;
            box-shadow: 0 4px 18px rgba(16, 24, 40, 0.07);
            height: 100%;
        }
        .kpi-label {
            color: #667085;
            font-size: 0.78rem;
            text-transform: uppercase;
            letter-spacing: 0.08em;
            font-weight: 700;
            margin-bottom: 0.3rem;
        }
        .kpi-value {
            color: #071D49;
            font-size: 1.75rem;
            line-height: 1.15;
            font-weight: 800;
        }
        .kpi-help {
            color: #667085;
            font-size: 0.82rem;
            margin-top: 0.25rem;
        }
        .decision-card {
            border-radius: 18px;
            padding: 1.2rem 1.2rem;
            color: white;
            box-shadow: 0 10px 26px rgba(16, 24, 40, 0.16);
            margin-bottom: 1rem;
        }
        .decision-title {
            font-size: 2rem;
            font-weight: 900;
            margin: 0;
        }
        .decision-subtitle {
            font-size: 0.95rem;
            opacity: 0.9;
            margin-top: 0.25rem;
        }
        .section-card {
            background: #FFFFFF;
            padding: 1rem;
            border-radius: 16px;
            border: 1px solid #EAECF0;
            box-shadow: 0 4px 18px rgba(16, 24, 40, 0.06);
            margin-bottom: 1rem;
        }
        .insight-box {
            background: #F9FAFB;
            border-left: 5px solid #F7B500;
            padding: 1rem;
            border-radius: 12px;
            margin-top: 0.5rem;
            color: #1D2939;
        }
        .small-muted {
            color: #667085;
            font-size: 0.86rem;
        }
        div[data-testid="stMetric"] {
            background: #FFFFFF;
            border: 1px solid #EAECF0;
            padding: 1rem;
            border-radius: 16px;
            box-shadow: 0 4px 18px rgba(16, 24, 40, 0.06);
        }
        .stDataFrame {
            border-radius: 14px;
        }
        .footer-note {
            color: #667085;
            font-size: 0.8rem;
            margin-top: 1.5rem;
        }
    </style>
    """,
    unsafe_allow_html=True,
)

# -----------------------------
# Utility functions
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


def fmt_money(value):
    value = float(value)
    if abs(value) >= 1_000_000:
        return f"USD {value / 1_000_000:,.1f}M"
    if abs(value) >= 1_000:
        return f"USD {value / 1_000:,.0f}k"
    return f"USD {value:,.0f}"


def fmt_number(value):
    return f"{float(value):,.0f}"


def fmt_pct(value):
    return f"{float(value):.1f}%"


def get_recommendation(final_score):
    if final_score >= 80:
        return {
            "label": "GO - INVEST",
            "color": "#118C4F",
            "band": "Green",
            "allocation_min": 0.80,
            "allocation_max": 1.00,
            "message": "Prioritize scale deployment, subject to outlet-level validation.",
        }
    if final_score >= 65:
        return {
            "label": "SELECTIVE INVEST",
            "color": "#D6A700",
            "band": "Yellow",
            "allocation_min": 0.40,
            "allocation_max": 0.70,
            "message": "Invest selectively in highest-return outlets and monitor execution risk.",
        }
    if final_score >= 50:
        return {
            "label": "HOLD / REASSESS",
            "color": "#E9782D",
            "band": "Orange",
            "allocation_min": 0.00,
            "allocation_max": 0.25,
            "message": "Limit deployment to pilots until economics or risk improves.",
        }
    return {
        "label": "NO GO",
        "color": "#C62828",
        "band": "Red",
        "allocation_min": 0.00,
        "allocation_max": 0.00,
        "message": "Do not allocate incremental cooler CAPEX under current assumptions.",
    }


def allocation_factor(final_score):
    rec = get_recommendation(final_score)
    if rec["allocation_max"] == 0:
        return 0.0
    if rec["band"] == "Green":
        return clamp(0.80 + (final_score - 80) / 20 * 0.20, 0.80, 1.00)
    if rec["band"] == "Yellow":
        return clamp(0.40 + (final_score - 65) / 15 * 0.30, 0.40, 0.70)
    if rec["band"] == "Orange":
        return clamp((final_score - 50) / 15 * 0.25, 0.00, 0.25)
    return 0.0


def calculate_market(row):
    cooler_coverage_gap = 100 - row["Cooler Coverage %"]
    cold_availability_gap = 100 - row["Cold Availability %"]
    numeric_distribution_gap = 100 - row["Numeric Distribution %"]
    zero_sales_opportunity = row["Zero Sales Outlets %"]
    market_share_gap = max(0, 60 - row["Market Share %"])

    opportunity_components = {
        "Cooler Coverage Gap": score_high_good(cooler_coverage_gap, 0, 75),
        "Cold Availability Gap": score_high_good(cold_availability_gap, 0, 60),
        "Numeric Distribution Gap": score_high_good(numeric_distribution_gap, 0, 65),
        "Zero Sales Opportunity": score_high_good(zero_sales_opportunity, 0, 35),
        "Market Share Gap": score_high_good(market_share_gap, 0, 45),
        "Volume Growth": score_high_good(row["Volume Growth %"], -10, 15),
        "Revenue Growth": score_high_good(row["Revenue Growth %"], -5, 20),
        "Strategic Priority": score_high_good(row["Strategic Priority Score"], 1, 5),
    }
    opportunity_score = np.mean(list(opportunity_components.values()))

    incremental_volume_per_cooler = row["Incremental Volume per Cooler (HL)"]
    incremental_revenue_per_cooler = incremental_volume_per_cooler * row["Net Revenue per HL (USD)"]
    incremental_ebitda_per_cooler = incremental_volume_per_cooler * row["EBITDA per HL (USD)"]
    net_annual_ebitda_per_cooler = incremental_ebitda_per_cooler - row["Maintenance Cost per Cooler per Year (USD)"]
    annual_roi = (net_annual_ebitda_per_cooler / row["Cost per Cooler (USD)"] * 100) if row["Cost per Cooler (USD)"] else 0
    calculated_payback = (row["Cost per Cooler (USD)"] / max(net_annual_ebitda_per_cooler / 12, 1)) if net_annual_ebitda_per_cooler > 0 else 60
    blended_payback = (calculated_payback * 0.6) + (row["Expected Payback (Months)"] * 0.4)

    return_components = {
        "Incremental Volume": score_high_good(incremental_volume_per_cooler, 5, 80),
        "Incremental Revenue": score_high_good(incremental_revenue_per_cooler, 250, 5_500),
        "Incremental EBITDA": score_high_good(incremental_ebitda_per_cooler, 50, 2_000),
        "Cost per Cooler": score_low_good(row["Cost per Cooler (USD)"], 250, 1_500),
        "Maintenance Cost": score_low_good(row["Maintenance Cost per Cooler per Year (USD)"], 20, 350),
        "ROI": score_high_good(max(row["Expected ROI %"], annual_roi), 0, 80),
        "Payback": score_low_good(blended_payback, 6, 36),
    }
    return_score = np.mean(list(return_components.values()))

    risk_components = {
        "Historical Impairment": score_high_good(row["Historical Impairment %"], 0, 30),
        "Cooler Loss/Theft": score_high_good(row["Cooler Loss/Theft %"], 0, 25),
        "Outlet Churn": score_high_good(row["Outlet Churn %"], 0, 35),
        "Execution Readiness Risk": score_low_good(row["Execution Readiness Score"], 1, 5),
        "Payback Risk": score_high_good(blended_payback, 6, 36),
    }
    risk_score = np.mean(list(risk_components.values()))

    raw_score = (opportunity_score * 0.40) + (return_score * 0.40) - (risk_score * 0.20)
    final_score = clamp(raw_score + 20)

    rec = get_recommendation(final_score)
    factor = allocation_factor(final_score)

    max_coolers_by_budget = math.floor(row["Total Available Budget (USD)"] / max(row["Cost per Cooler (USD)"], 1))
    strategic_weight = row["Strategic Weight for Zone"]
    opportunity_multiplier = clamp((opportunity_score / 100) * (strategic_weight / 1.0), 0.25, 1.25)
    feasible_coolers = min(row["Maximum Number of Coolers Available"], max_coolers_by_budget)
    recommended_coolers = int(max(0, min(feasible_coolers, math.floor(feasible_coolers * factor * opportunity_multiplier))))

    recommended_capex = recommended_coolers * row["Cost per Cooler (USD)"]
    expected_incremental_volume = recommended_coolers * incremental_volume_per_cooler
    expected_incremental_revenue = expected_incremental_volume * row["Net Revenue per HL (USD)"]
    expected_incremental_ebitda = expected_incremental_volume * row["EBITDA per HL (USD)"]
    expected_maintenance = recommended_coolers * row["Maintenance Cost per Cooler per Year (USD)"]
    net_incremental_ebitda = expected_incremental_ebitda - expected_maintenance
    estimated_roi = (net_incremental_ebitda / recommended_capex * 100) if recommended_capex > 0 else 0
    expected_payback = (recommended_capex / max(net_incremental_ebitda / 12, 1)) if net_incremental_ebitda > 0 and recommended_capex > 0 else 0

    confidence_score = clamp(
        final_score * 0.45
        + row["Execution Readiness Score"] / 5 * 100 * 0.25
        + (100 - risk_score) * 0.20
        + score_high_good(row["Strategic Priority Score"], 1, 5) * 0.10
    )

    return {
        "Opportunity Score": round(opportunity_score, 1),
        "Return Score": round(return_score, 1),
        "Risk Score": round(risk_score, 1),
        "Final Investment Score": round(final_score, 1),
        "Recommendation": rec["label"],
        "Recommendation Band": rec["band"],
        "Recommendation Color": rec["color"],
        "Recommended CAPEX": round(recommended_capex, 0),
        "Recommended Coolers": recommended_coolers,
        "Expected Incremental Volume": round(expected_incremental_volume, 0),
        "Expected Incremental Revenue": round(expected_incremental_revenue, 0),
        "Expected Incremental EBITDA": round(net_incremental_ebitda, 0),
        "Expected Payback": round(expected_payback, 1),
        "Estimated ROI": round(estimated_roi, 1),
        "Confidence Score": round(confidence_score, 1),
        "Opportunity Components": opportunity_components,
        "Return Components": return_components,
        "Risk Components": risk_components,
        "Annual ROI Calculated": round(annual_roi, 1),
        "Blended Payback": round(blended_payback, 1),
    }


def enrich_dataframe(df):
    records = []
    for _, row in df.iterrows():
        result = calculate_market(row)
        flat_result = {k: v for k, v in result.items() if not isinstance(v, dict)}
        records.append({**row.to_dict(), **flat_result})
    return pd.DataFrame(records)


def executive_summary(row, result):
    recommendation = result["Recommendation"]
    country = row["Country"]
    zone = row["Zone"]

    reasons = []
    if result["Opportunity Score"] >= 75:
        reasons.append("opportunity is high, with meaningful cold availability and cooler coverage gaps")
    elif result["Opportunity Score"] >= 60:
        reasons.append("opportunity is moderate, with selected gaps that can be monetized")
    else:
        reasons.append("opportunity is constrained under the current market assumptions")

    if result["Return Score"] >= 75:
        reasons.append("the return profile is attractive, supported by volume uplift and strong EBITDA per HL")
    elif result["Return Score"] >= 60:
        reasons.append("returns are acceptable but should be targeted to the highest-throughput outlets")
    else:
        reasons.append("returns are below preferred thresholds and require stronger outlet productivity")

    if result["Risk Score"] >= 60:
        reasons.append("risk is elevated, mainly from impairment, churn, loss/theft or payback exposure")
    elif result["Risk Score"] >= 40:
        reasons.append("risk is manageable but requires tight controls and outlet-level governance")
    else:
        reasons.append("risk appears contained relative to the potential upside")

    capex = fmt_money(result["Recommended CAPEX"])
    coolers = fmt_number(result["Recommended Coolers"])
    ebitda = fmt_money(result["Expected Incremental EBITDA"])
    payback = f"{result['Expected Payback']:.1f} months" if result["Expected Payback"] else "not applicable"

    action = {
        "GO - INVEST": "prioritizing scaled deployment in high-volume outlets and low cold-availability regions",
        "SELECTIVE INVEST": "focusing deployment on outlets with strongest payback and lowest execution risk",
        "HOLD / REASSESS": "running a controlled pilot before committing material CAPEX",
        "NO GO": "withholding CAPEX until the economics or risk profile improves",
    }[recommendation]

    return (
        f"{country} in {zone} receives a {recommendation} recommendation because "
        + ", ".join(reasons)
        + f". The model recommends {action}. Recommended investment is {capex}, equivalent to "
        f"{coolers} coolers, with expected incremental EBITDA of {ebitda} and an estimated payback of {payback}."
    )


@st.cache_data
def load_sample_data():
    data = [
        # MAZ
        ["MAZ", "Mexico", 42, 58, 68, 18, 47, 12800000, 4.5, 7.0, 5, 620, 90, 42, 58, 23, 44, 16, 9, 5, 7, 4, 5_000_000, 8000, 1.15],
        ["MAZ", "Colombia", 38, 54, 63, 21, 41, 7200000, 5.0, 8.0, 5, 590, 85, 39, 52, 21, 42, 17, 10, 6, 8, 4, 3_200_000, 6000, 1.10],
        ["MAZ", "Peru", 33, 49, 59, 24, 36, 4100000, 6.2, 8.6, 5, 560, 80, 37, 49, 20, 46, 15, 12, 7, 9, 4, 2_500_000, 5000, 1.12],
        ["MAZ", "Ecuador", 31, 46, 55, 26, 34, 2100000, 4.9, 7.5, 4, 540, 75, 31, 45, 18, 39, 18, 13, 8, 10, 3, 1_500_000, 3500, 1.00],
        ["MAZ", "Dominican Republic", 36, 52, 60, 22, 38, 1800000, 4.0, 6.8, 4, 575, 90, 34, 54, 20, 41, 18, 11, 8, 9, 4, 1_400_000, 2600, 1.00],
        ["MAZ", "Guatemala", 29, 44, 52, 28, 31, 1600000, 5.8, 7.9, 4, 520, 75, 30, 43, 17, 36, 20, 16, 10, 12, 3, 1_200_000, 2400, 0.95],
        ["MAZ", "Costa Rica", 48, 61, 69, 15, 43, 900000, 2.8, 5.2, 3, 650, 95, 29, 62, 24, 38, 16, 7, 4, 6, 4, 950000, 1600, 0.90],
        ["MAZ", "Panama", 45, 60, 66, 16, 40, 850000, 3.1, 5.6, 3, 640, 95, 28, 60, 23, 37, 16, 8, 5, 6, 4, 850000, 1400, 0.88],
        ["MAZ", "El Salvador", 27, 40, 49, 30, 29, 750000, 5.4, 7.1, 3, 500, 70, 26, 39, 16, 33, 21, 17, 11, 13, 3, 700000, 1400, 0.85],
        ["MAZ", "Honduras", 26, 39, 47, 31, 27, 690000, 4.8, 6.7, 3, 500, 70, 25, 38, 15, 31, 22, 18, 12, 14, 2, 650000, 1300, 0.82],
        ["MAZ", "Nicaragua", 24, 37, 45, 33, 25, 520000, 4.5, 6.2, 3, 490, 70, 23, 36, 14, 29, 22, 19, 13, 15, 2, 550000, 1200, 0.80],
        # LAS
        ["LAS", "Brazil", 55, 68, 75, 12, 52, 23000000, 2.4, 6.0, 5, 700, 105, 44, 70, 25, 43, 17, 8, 5, 7, 4, 6_500_000, 9000, 1.20],
        ["LAS", "Argentina", 39, 52, 61, 23, 37, 5400000, 3.5, 9.0, 4, 650, 100, 36, 65, 22, 35, 21, 15, 8, 13, 3, 2_000_000, 4000, 0.96],
        ["LAS", "Chile", 62, 72, 78, 10, 49, 2500000, 1.5, 5.5, 3, 760, 110, 35, 74, 26, 39, 18, 6, 4, 5, 5, 1_700_000, 2500, 0.92],
        ["LAS", "Paraguay", 34, 47, 55, 25, 33, 820000, 4.4, 6.4, 3, 530, 80, 28, 44, 17, 34, 20, 12, 8, 10, 3, 700000, 1300, 0.86],
        ["LAS", "Uruguay", 58, 69, 73, 12, 46, 740000, 1.1, 4.8, 2, 760, 115, 26, 75, 27, 33, 19, 5, 4, 5, 4, 650000, 900, 0.75],
        ["LAS", "Bolivia", 28, 41, 50, 29, 28, 600000, 4.6, 6.0, 3, 500, 70, 24, 36, 14, 30, 23, 18, 12, 14, 2, 520000, 1100, 0.78],
        # Other Zones
        ["North America", "United States", 71, 78, 82, 7, 41, 31000000, 1.8, 4.0, 4, 920, 140, 38, 105, 35, 30, 23, 5, 3, 5, 5, 5_500_000, 5000, 0.95],
        ["North America", "Canada", 68, 76, 80, 8, 38, 4300000, 1.6, 3.7, 3, 900, 135, 34, 102, 34, 28, 24, 4, 3, 5, 5, 1_600_000, 1600, 0.80],
        ["Europe", "United Kingdom", 63, 74, 79, 9, 34, 5200000, 1.2, 4.2, 4, 820, 120, 31, 88, 30, 29, 24, 5, 4, 6, 4, 1_800_000, 2200, 0.86],
        ["Europe", "Germany", 66, 75, 81, 8, 36, 6900000, 1.0, 3.8, 4, 850, 125, 32, 90, 31, 30, 23, 4, 3, 5, 4, 2_000_000, 2300, 0.88],
        ["Europe", "Spain", 52, 66, 72, 14, 39, 4100000, 2.1, 4.9, 4, 760, 115, 34, 82, 28, 33, 21, 7, 5, 7, 4, 1_700_000, 2200, 0.90],
        ["Africa", "South Africa", 35, 50, 58, 25, 33, 3900000, 4.2, 7.0, 5, 580, 85, 36, 52, 20, 39, 17, 14, 10, 11, 3, 2_200_000, 4200, 1.05],
        ["Africa", "Nigeria", 24, 36, 45, 34, 28, 6100000, 6.5, 9.5, 5, 540, 80, 43, 48, 18, 44, 16, 20, 14, 18, 2, 2_800_000, 5500, 1.12],
        ["Africa", "Tanzania", 21, 34, 42, 35, 24, 1800000, 6.0, 8.7, 4, 510, 75, 35, 42, 16, 36, 19, 19, 13, 16, 2, 1_100_000, 2500, 0.92],
        ["APAC", "China", 48, 61, 70, 15, 28, 14500000, 3.6, 6.4, 5, 680, 105, 38, 72, 24, 40, 18, 8, 6, 8, 4, 4_500_000, 6800, 1.05],
        ["APAC", "South Korea", 59, 70, 76, 11, 31, 2800000, 2.0, 4.6, 3, 790, 120, 30, 86, 29, 31, 22, 5, 4, 6, 5, 1_300_000, 1600, 0.82],
        ["APAC", "India", 22, 38, 46, 32, 20, 9800000, 7.2, 10.5, 5, 500, 72, 41, 40, 15, 42, 17, 18, 12, 15, 3, 3_200_000, 7000, 1.10],
    ]

    columns = [
        "Zone", "Country", "Cooler Coverage %", "Cold Availability %", "Numeric Distribution %",
        "Zero Sales Outlets %", "Market Share %", "Annual Volume (HL)", "Volume Growth %",
        "Revenue Growth %", "Strategic Priority Score", "Cost per Cooler (USD)",
        "Maintenance Cost per Cooler per Year (USD)", "Incremental Volume per Cooler (HL)",
        "Net Revenue per HL (USD)", "EBITDA per HL (USD)", "Expected ROI %",
        "Expected Payback (Months)", "Historical Impairment %", "Cooler Loss/Theft %",
        "Outlet Churn %", "Execution Readiness Score", "Total Available Budget (USD)",
        "Maximum Number of Coolers Available", "Strategic Weight for Zone"
    ]
    return pd.DataFrame(data, columns=columns)


def create_logo_header():
    col_logo, col_title = st.columns([1, 5])
    with col_logo:
        if LOGO_PATH.exists():
            st.image(str(LOGO_PATH), use_container_width=True)
        else:
            st.markdown(
                """
                <div class="abi-logo-box" style="background:#071D49; border-color:#F7B500; color:white; min-height:84px; display:flex; align-items:center; justify-content:center;">
                    ABI LOGO<br/>assets/abi_logo.png
                </div>
                """,
                unsafe_allow_html=True,
            )
    with col_title:
        st.markdown(
            f"""
            <div class="hero">
                <h1>{APP_TITLE}</h1>
                <p>Interactive decision-support tool to prioritize cooler CAPEX across Zones and Countries using Opportunity, Return and Risk.</p>
            </div>
            """,
            unsafe_allow_html=True,
        )


def kpi_card(label, value, help_text=""):
    st.markdown(
        f"""
        <div class="kpi-card">
            <div class="kpi-label">{label}</div>
            <div class="kpi-value">{value}</div>
            <div class="kpi-help">{help_text}</div>
        </div>
        """,
        unsafe_allow_html=True,
    )


def decision_card(result):
    rec = get_recommendation(result["Final Investment Score"])
    st.markdown(
        f"""
        <div class="decision-card" style="background:{rec['color']};">
            <p class="decision-title">{rec['label']}</p>
            <div class="decision-subtitle">Investment Score: {result['Final Investment Score']:.1f} / 100 | Confidence: {result['Confidence Score']:.1f}%</div>
            <div class="decision-subtitle">{rec['message']}</div>
        </div>
        """,
        unsafe_allow_html=True,
    )


def score_gauge(value, title, color="#071D49"):
    fig = go.Figure(go.Indicator(
        mode="gauge+number",
        value=value,
        number={"suffix": "/100", "font": {"size": 30}},
        title={"text": title, "font": {"size": 16}},
        gauge={
            "axis": {"range": [0, 100]},
            "bar": {"color": color},
            "bgcolor": "white",
            "borderwidth": 1,
            "bordercolor": "#EAECF0",
            "steps": [
                {"range": [0, 50], "color": "#FDECEC"},
                {"range": [50, 65], "color": "#FFF1E8"},
                {"range": [65, 80], "color": "#FFF7D6"},
                {"range": [80, 100], "color": "#E7F6EC"},
            ],
        },
    ))
    fig.update_layout(height=250, margin=dict(l=20, r=20, t=45, b=10))
    return fig


def plot_bar(df, x, y, title, color=None, orientation="v"):
    if orientation == "h":
        fig = px.bar(df, x=x, y=y, orientation="h", title=title, text=x, color=color)
        fig.update_layout(yaxis={"categoryorder": "total ascending"})
    else:
        fig = px.bar(df, x=x, y=y, title=title, text=y, color=color)
    fig.update_traces(texttemplate="%{text:.1f}", textposition="outside", cliponaxis=False)
    fig.update_layout(
        title_font=dict(size=18, color="#071D49"),
        plot_bgcolor="white",
        paper_bgcolor="white",
        margin=dict(l=20, r=20, t=60, b=40),
        legend_title_text="",
    )
    return fig


sample_df = load_sample_data()
scored_df = enrich_dataframe(sample_df)

# -----------------------------
# Sidebar navigation
# -----------------------------
with st.sidebar:
    if LOGO_PATH.exists():
        st.image(str(LOGO_PATH), use_container_width=True)
    else:
        st.markdown("**ABI logo placeholder**")
        st.caption("Add official logo at `assets/abi_logo.png`")

    st.markdown("### Navigation")
    page = st.radio(
        "Choose view",
        [
            "Global View",
            "Zone View",
            "Country Simulation View",
            "Portfolio Simulator",
            "What-If Simulator",
            "Methodology",
        ],
        label_visibility="collapsed",
    )

    st.markdown("---")
    st.markdown("### Global Constraint")
    global_budget = st.number_input(
        "Total Global Budget (USD)",
        min_value=0,
        value=20_000_000,
        step=500_000,
        format="%d",
        help="Used in the Portfolio Simulator and Zone Allocation Engine.",
    )

create_logo_header()

# -----------------------------
# Global View
# -----------------------------
if page == "Global View":
    st.subheader("Global investment attractiveness")

    zone_summary = (
        scored_df.groupby("Zone")
        .agg(
            Countries=("Country", "count"),
            Avg_Score=("Final Investment Score", "mean"),
            Avg_ROI=("Estimated ROI", "mean"),
            Avg_Risk=("Risk Score", "mean"),
            Recommended_CAPEX=("Recommended CAPEX", "sum"),
            Incremental_EBITDA=("Expected Incremental EBITDA", "sum"),
            Recommended_Coolers=("Recommended Coolers", "sum"),
        )
        .reset_index()
    )
    zone_summary["Attractiveness Weight"] = (
        zone_summary["Avg_Score"] * (zone_summary["Avg_ROI"].clip(lower=0) + 1) * ((100 - zone_summary["Avg_Risk"]) / 100)
    )
    weight_sum = zone_summary["Attractiveness Weight"].sum()
    zone_summary["Recommended Budget Allocation"] = np.where(
        weight_sum > 0,
        global_budget * zone_summary["Attractiveness Weight"] / weight_sum,
        0,
    )

    c1, c2, c3, c4 = st.columns(4)
    with c1:
        kpi_card("Markets evaluated", fmt_number(len(scored_df)), "Countries in the sample portfolio")
    with c2:
        kpi_card("Average score", f"{scored_df['Final Investment Score'].mean():.1f}", "Global investment score")
    with c3:
        kpi_card("Recommended CAPEX", fmt_money(scored_df["Recommended CAPEX"].sum()), "Before global budget reallocation")
    with c4:
        kpi_card("Projected EBITDA", fmt_money(scored_df["Expected Incremental EBITDA"].sum()), "Net of estimated maintenance cost")

    st.markdown("#### Zone Allocation Engine")
    display_zone = zone_summary.sort_values("Avg_Score", ascending=False).copy()
    display_zone["Avg_Score"] = display_zone["Avg_Score"].round(1)
    display_zone["Avg_ROI"] = display_zone["Avg_ROI"].round(1)
    display_zone["Avg_Risk"] = display_zone["Avg_Risk"].round(1)
    display_zone["Recommended Budget Allocation"] = display_zone["Recommended Budget Allocation"].round(0)
    st.dataframe(
        display_zone[[
            "Zone", "Countries", "Avg_Score", "Avg_ROI", "Avg_Risk",
            "Recommended Budget Allocation", "Recommended_Coolers", "Incremental_EBITDA"
        ]],
        use_container_width=True,
        hide_index=True,
    )

    col_a, col_b = st.columns(2)
    with col_a:
        fig = plot_bar(display_zone, x="Avg_Score", y="Zone", title="Global Zone Ranking by Investment Score", orientation="h")
        st.plotly_chart(fig, use_container_width=True)
    with col_b:
        capex_chart = display_zone.sort_values("Recommended Budget Allocation", ascending=True)
        fig = px.bar(
            capex_chart,
            x="Recommended Budget Allocation",
            y="Zone",
            orientation="h",
            title="Recommended CAPEX Allocation by Zone",
            text="Recommended Budget Allocation",
        )
        fig.update_traces(texttemplate="USD %{text:,.0f}", textposition="outside", cliponaxis=False)
        fig.update_layout(plot_bgcolor="white", paper_bgcolor="white", title_font=dict(size=18, color="#071D49"))
        st.plotly_chart(fig, use_container_width=True)

    col_c, col_d = st.columns(2)
    with col_c:
        fig = px.scatter(
            scored_df,
            x="Risk Score",
            y="Opportunity Score",
            size="Recommended CAPEX",
            color="Zone",
            hover_name="Country",
            title="Opportunity vs Risk",
        )
        fig.update_layout(plot_bgcolor="white", paper_bgcolor="white", title_font=dict(size=18, color="#071D49"))
        st.plotly_chart(fig, use_container_width=True)
    with col_d:
        fig = px.scatter(
            scored_df,
            x="Estimated ROI",
            y="Final Investment Score",
            size="Expected Incremental EBITDA",
            color="Recommendation Band",
            hover_name="Country",
            title="ROI vs Investment Score",
        )
        fig.update_layout(plot_bgcolor="white", paper_bgcolor="white", title_font=dict(size=18, color="#071D49"))
        st.plotly_chart(fig, use_container_width=True)

    st.markdown("#### Country Ranking")
    ranking = scored_df.sort_values("Final Investment Score", ascending=False).head(15)
    fig = plot_bar(ranking.sort_values("Final Investment Score"), x="Final Investment Score", y="Country", title="Top Countries by Investment Score", color="Zone", orientation="h")
    st.plotly_chart(fig, use_container_width=True)

# -----------------------------
# Zone View
# -----------------------------
elif page == "Zone View":
    st.subheader("Zone drill-down")
    zone = st.selectbox("Select Zone", sorted(scored_df["Zone"].unique()))
    zone_df = scored_df[scored_df["Zone"] == zone].sort_values("Final Investment Score", ascending=False)

    c1, c2, c3, c4 = st.columns(4)
    with c1:
        st.metric("Countries", len(zone_df))
    with c2:
        st.metric("Average Score", f"{zone_df['Final Investment Score'].mean():.1f}")
    with c3:
        st.metric("Recommended CAPEX", fmt_money(zone_df["Recommended CAPEX"].sum()))
    with c4:
        st.metric("Expected EBITDA", fmt_money(zone_df["Expected Incremental EBITDA"].sum()))

    col_a, col_b = st.columns(2)
    with col_a:
        fig = plot_bar(zone_df.sort_values("Final Investment Score"), x="Final Investment Score", y="Country", title=f"{zone} Country Ranking", color="Recommendation Band", orientation="h")
        st.plotly_chart(fig, use_container_width=True)
    with col_b:
        fig = px.histogram(zone_df, x="Final Investment Score", nbins=8, title="Investment Score Distribution", color="Recommendation Band")
        fig.update_layout(plot_bgcolor="white", paper_bgcolor="white", title_font=dict(size=18, color="#071D49"))
        st.plotly_chart(fig, use_container_width=True)

    st.markdown("#### Country recommendation table")
    table = zone_df[[
        "Country", "Final Investment Score", "Recommendation", "Opportunity Score", "Return Score", "Risk Score",
        "Recommended CAPEX", "Recommended Coolers", "Expected Incremental EBITDA", "Estimated ROI", "Expected Payback", "Confidence Score"
    ]].copy()
    st.dataframe(table, use_container_width=True, hide_index=True)

# -----------------------------
# Country Simulation View
# -----------------------------
elif page == "Country Simulation View":
    st.subheader("Country Simulation View")
    st.caption("Modify the assumptions manually and see the investment recommendation update immediately.")

    selected_zone = st.selectbox("Zone", sorted(sample_df["Zone"].unique()), key="country_zone")
    country_options = sorted(sample_df[sample_df["Zone"] == selected_zone]["Country"].unique())
    selected_country = st.selectbox("Country", country_options, key="country_select")
    base_row = sample_df[(sample_df["Zone"] == selected_zone) & (sample_df["Country"] == selected_country)].iloc[0].to_dict()

    st.markdown("### Input Panel")
    col1, col2, col3, col4 = st.columns(4)

    with col1:
        st.markdown("#### Opportunity KPIs")
        base_row["Cooler Coverage %"] = st.slider("Cooler Coverage %", 0.0, 100.0, float(base_row["Cooler Coverage %"]), 1.0)
        base_row["Cold Availability %"] = st.slider("Cold Availability %", 0.0, 100.0, float(base_row["Cold Availability %"]), 1.0)
        base_row["Numeric Distribution %"] = st.slider("Numeric Distribution %", 0.0, 100.0, float(base_row["Numeric Distribution %"]), 1.0)
        base_row["Zero Sales Outlets %"] = st.slider("Zero Sales Outlets %", 0.0, 60.0, float(base_row["Zero Sales Outlets %"]), 1.0)
        base_row["Market Share %"] = st.slider("Market Share %", 0.0, 100.0, float(base_row["Market Share %"]), 1.0)
        base_row["Annual Volume (HL)"] = st.number_input("Annual Volume (HL)", 0, 100_000_000, int(base_row["Annual Volume (HL)"]), 50_000)
        base_row["Volume Growth %"] = st.slider("Volume Growth %", -20.0, 30.0, float(base_row["Volume Growth %"]), 0.1)
        base_row["Revenue Growth %"] = st.slider("Revenue Growth %", -20.0, 40.0, float(base_row["Revenue Growth %"]), 0.1)
        base_row["Strategic Priority Score"] = st.slider("Strategic Priority Score", 1, 5, int(base_row["Strategic Priority Score"]), 1)

    with col2:
        st.markdown("#### Return KPIs")
        base_row["Cost per Cooler (USD)"] = st.number_input("Cost per Cooler (USD)", 100, 5000, int(base_row["Cost per Cooler (USD)"]), 10)
        base_row["Maintenance Cost per Cooler per Year (USD)"] = st.number_input("Maintenance Cost per Cooler per Year (USD)", 0, 1000, int(base_row["Maintenance Cost per Cooler per Year (USD)"]), 5)
        base_row["Incremental Volume per Cooler (HL)"] = st.slider("Incremental Volume per Cooler (HL)", 0.0, 120.0, float(base_row["Incremental Volume per Cooler (HL)"]), 1.0)
        base_row["Net Revenue per HL (USD)"] = st.number_input("Net Revenue per HL (USD)", 0, 500, int(base_row["Net Revenue per HL (USD)"]), 1)
        base_row["EBITDA per HL (USD)"] = st.number_input("EBITDA per HL (USD)", 0, 200, int(base_row["EBITDA per HL (USD)"]), 1)
        base_row["Expected ROI %"] = st.slider("Expected ROI %", 0.0, 150.0, float(base_row["Expected ROI %"]), 0.5)
        base_row["Expected Payback (Months)"] = st.slider("Expected Payback (Months)", 1.0, 60.0, float(base_row["Expected Payback (Months)"]), 0.5)

    with col3:
        st.markdown("#### Risk KPIs")
        base_row["Historical Impairment %"] = st.slider("Historical Impairment %", 0.0, 60.0, float(base_row["Historical Impairment %"]), 0.5)
        base_row["Cooler Loss/Theft %"] = st.slider("Cooler Loss/Theft %", 0.0, 50.0, float(base_row["Cooler Loss/Theft %"]), 0.5)
        base_row["Outlet Churn %"] = st.slider("Outlet Churn %", 0.0, 60.0, float(base_row["Outlet Churn %"]), 0.5)
        base_row["Execution Readiness Score"] = st.slider("Execution Readiness Score", 1, 5, int(base_row["Execution Readiness Score"]), 1)

    with col4:
        st.markdown("#### Investment Constraints")
        base_row["Total Available Budget (USD)"] = st.number_input("Total Available Budget (USD)", 0, 100_000_000, int(base_row["Total Available Budget (USD)"]), 100_000)
        base_row["Maximum Number of Coolers Available"] = st.number_input("Maximum Number of Coolers Available", 0, 100_000, int(base_row["Maximum Number of Coolers Available"]), 100)
        base_row["Strategic Weight for Zone"] = st.slider("Strategic Weight for Zone", 0.5, 1.5, float(base_row["Strategic Weight for Zone"]), 0.05)

    result = calculate_market(pd.Series(base_row))

    st.markdown("### Recommendation")
    decision_card(result)

    c1, c2, c3, c4 = st.columns(4)
    with c1:
        st.metric("Recommended CAPEX", fmt_money(result["Recommended CAPEX"]))
    with c2:
        st.metric("Recommended Coolers", fmt_number(result["Recommended Coolers"]))
    with c3:
        st.metric("Incremental EBITDA", fmt_money(result["Expected Incremental EBITDA"]))
    with c4:
        st.metric("Estimated ROI", fmt_pct(result["Estimated ROI"]))

    col_g1, col_g2, col_g3 = st.columns(3)
    with col_g1:
        st.plotly_chart(score_gauge(result["Opportunity Score"], "Opportunity", "#113B7A"), use_container_width=True)
    with col_g2:
        st.plotly_chart(score_gauge(result["Return Score"], "Return", "#118C4F"), use_container_width=True)
    with col_g3:
        st.plotly_chart(score_gauge(result["Risk Score"], "Risk", "#C62828"), use_container_width=True)

    st.markdown("### AI Executive Recommendation")
    st.markdown(f"<div class='insight-box'>{executive_summary(base_row, result)}</div>", unsafe_allow_html=True)

    st.markdown("### Driver Breakdown")
    comp_df = pd.DataFrame({
        "Driver": list(result["Opportunity Components"].keys()) + list(result["Return Components"].keys()) + list(result["Risk Components"].keys()),
        "Score": list(result["Opportunity Components"].values()) + list(result["Return Components"].values()) + list(result["Risk Components"].values()),
        "Pillar": ["Opportunity"] * len(result["Opportunity Components"]) + ["Return"] * len(result["Return Components"]) + ["Risk"] * len(result["Risk Components"]),
    })
    fig = px.bar(comp_df, x="Score", y="Driver", color="Pillar", orientation="h", title="Score Drivers by Pillar")
    fig.update_layout(yaxis={"categoryorder": "total ascending"}, plot_bgcolor="white", paper_bgcolor="white", title_font=dict(size=18, color="#071D49"), height=650)
    st.plotly_chart(fig, use_container_width=True)

# -----------------------------
# Portfolio Simulator
# -----------------------------
elif page == "Portfolio Simulator":
    st.subheader("Portfolio Simulator")
    st.caption("Add, remove and edit markets directly. Then run a global allocation simulation.")

    portfolio_cols = [
        "Zone", "Country", "Cooler Coverage %", "Cold Availability %", "Numeric Distribution %", "Zero Sales Outlets %",
        "Market Share %", "Annual Volume (HL)", "Volume Growth %", "Revenue Growth %", "Strategic Priority Score",
        "Cost per Cooler (USD)", "Maintenance Cost per Cooler per Year (USD)", "Incremental Volume per Cooler (HL)",
        "Net Revenue per HL (USD)", "EBITDA per HL (USD)", "Expected ROI %", "Expected Payback (Months)",
        "Historical Impairment %", "Cooler Loss/Theft %", "Outlet Churn %", "Execution Readiness Score",
        "Total Available Budget (USD)", "Maximum Number of Coolers Available", "Strategic Weight for Zone"
    ]

    default_portfolio = sample_df[portfolio_cols].copy()
    edited_df = st.data_editor(
        default_portfolio,
        num_rows="dynamic",
        use_container_width=True,
        height=420,
        key="portfolio_editor",
    )

    run = st.button("RUN PORTFOLIO SIMULATION", type="primary", use_container_width=True)
    if run:
        clean_df = edited_df.dropna(subset=["Zone", "Country"]).copy()
        for col in portfolio_cols:
            if col not in ["Zone", "Country"]:
                clean_df[col] = pd.to_numeric(clean_df[col], errors="coerce").fillna(0)
        sim_df = enrich_dataframe(clean_df)

        sim_df["Allocation Weight"] = (
            sim_df["Final Investment Score"]
            * (sim_df["Estimated ROI"].clip(lower=0) + 1)
            * ((100 - sim_df["Risk Score"]) / 100)
            * sim_df["Strategic Weight for Zone"]
        )
        sim_df["Allocation Weight"] = np.where(sim_df["Recommendation"] == "NO GO", 0, sim_df["Allocation Weight"])
        total_weight = sim_df["Allocation Weight"].sum()
        sim_df["Budget Allocation %"] = np.where(total_weight > 0, sim_df["Allocation Weight"] / total_weight * 100, 0)
        sim_df["Recommended CAPEX Allocation"] = global_budget * sim_df["Budget Allocation %"] / 100
        sim_df["Recommended Cooler Allocation"] = np.floor(
            np.minimum(sim_df["Maximum Number of Coolers Available"], sim_df["Recommended CAPEX Allocation"] / sim_df["Cost per Cooler (USD)"].replace(0, np.nan))
        ).fillna(0).astype(int)
        sim_df["Recommended CAPEX Allocation"] = sim_df["Recommended Cooler Allocation"] * sim_df["Cost per Cooler (USD)"]
        sim_df["Incremental EBITDA Allocation"] = (
            sim_df["Recommended Cooler Allocation"]
            * sim_df["Incremental Volume per Cooler (HL)"]
            * sim_df["EBITDA per HL (USD)"]
            - sim_df["Recommended Cooler Allocation"] * sim_df["Maintenance Cost per Cooler per Year (USD)"]
        )

        c1, c2, c3, c4 = st.columns(4)
        with c1:
            st.metric("Markets simulated", len(sim_df))
        with c2:
            st.metric("Allocated CAPEX", fmt_money(sim_df["Recommended CAPEX Allocation"].sum()))
        with c3:
            st.metric("Coolers allocated", fmt_number(sim_df["Recommended Cooler Allocation"].sum()))
        with c4:
            st.metric("Expected EBITDA", fmt_money(sim_df["Incremental EBITDA Allocation"].sum()))

        tabs = st.tabs(["Investment Score", "Incremental EBITDA", "ROI", "Allocation Table", "Zone Allocation"])
        with tabs[0]:
            rank = sim_df.sort_values("Final Investment Score", ascending=False)
            st.plotly_chart(plot_bar(rank.sort_values("Final Investment Score"), x="Final Investment Score", y="Country", title="Ranking by Investment Score", color="Zone", orientation="h"), use_container_width=True)
        with tabs[1]:
            rank = sim_df.sort_values("Incremental EBITDA Allocation", ascending=False)
            fig = px.bar(rank.head(20).sort_values("Incremental EBITDA Allocation"), x="Incremental EBITDA Allocation", y="Country", color="Zone", orientation="h", title="Ranking by Incremental EBITDA", text="Incremental EBITDA Allocation")
            fig.update_traces(texttemplate="USD %{text:,.0f}", textposition="outside", cliponaxis=False)
            fig.update_layout(plot_bgcolor="white", paper_bgcolor="white", title_font=dict(size=18, color="#071D49"))
            st.plotly_chart(fig, use_container_width=True)
        with tabs[2]:
            rank = sim_df.sort_values("Estimated ROI", ascending=False)
            st.plotly_chart(plot_bar(rank.head(20).sort_values("Estimated ROI"), x="Estimated ROI", y="Country", title="Ranking by ROI", color="Zone", orientation="h"), use_container_width=True)
        with tabs[3]:
            output_cols = [
                "Zone", "Country", "Final Investment Score", "Recommendation", "Estimated ROI", "Risk Score",
                "Recommended CAPEX Allocation", "Recommended Cooler Allocation", "Budget Allocation %", "Incremental EBITDA Allocation"
            ]
            show = sim_df[output_cols].sort_values("Final Investment Score", ascending=False).copy()
            show["Budget Allocation %"] = show["Budget Allocation %"].round(1)
            st.dataframe(show, use_container_width=True, hide_index=True)
        with tabs[4]:
            zone_alloc = sim_df.groupby("Zone").agg(
                CAPEX=("Recommended CAPEX Allocation", "sum"),
                Coolers=("Recommended Cooler Allocation", "sum"),
                EBITDA=("Incremental EBITDA Allocation", "sum"),
                Avg_Score=("Final Investment Score", "mean"),
            ).reset_index()
            fig = px.bar(zone_alloc.sort_values("CAPEX"), x="CAPEX", y="Zone", orientation="h", title="CAPEX Allocation by Zone", text="CAPEX")
            fig.update_traces(texttemplate="USD %{text:,.0f}", textposition="outside", cliponaxis=False)
            fig.update_layout(plot_bgcolor="white", paper_bgcolor="white", title_font=dict(size=18, color="#071D49"))
            st.plotly_chart(fig, use_container_width=True)
            st.dataframe(zone_alloc, use_container_width=True, hide_index=True)
    else:
        st.info("Edit the portfolio table, then click RUN PORTFOLIO SIMULATION.")

# -----------------------------
# What-If Simulator
# -----------------------------
elif page == "What-If Simulator":
    st.subheader("What-If Simulator")
    st.caption("Change key assumptions and compare base versus revised recommendation.")

    base_country = st.selectbox("Select market", scored_df["Country"].tolist(), key="whatif_country")
    original_row = sample_df[sample_df["Country"] == base_country].iloc[0].to_dict()
    revised_row = original_row.copy()

    st.markdown("### Scenario controls")
    col1, col2, col3, col4 = st.columns(4)
    with col1:
        revised_row["Cooler Coverage %"] = st.slider("Revised Cooler Coverage %", 0.0, 100.0, float(original_row["Cooler Coverage %"]), 1.0)
        revised_row["Cold Availability %"] = st.slider("Revised Cold Availability %", 0.0, 100.0, float(original_row["Cold Availability %"]), 1.0)
    with col2:
        revised_row["Historical Impairment %"] = st.slider("Revised Historical Impairment %", 0.0, 60.0, float(original_row["Historical Impairment %"]), 0.5)
        revised_row["Cooler Loss/Theft %"] = st.slider("Revised Cooler Loss/Theft %", 0.0, 50.0, float(original_row["Cooler Loss/Theft %"]), 0.5)
    with col3:
        revised_row["Expected Payback (Months)"] = st.slider("Revised Payback (Months)", 1.0, 60.0, float(original_row["Expected Payback (Months)"]), 0.5)
        revised_row["Expected ROI %"] = st.slider("Revised ROI %", 0.0, 150.0, float(original_row["Expected ROI %"]), 0.5)
    with col4:
        revised_row["Incremental Volume per Cooler (HL)"] = st.slider("Revised Incremental Volume per Cooler", 0.0, 120.0, float(original_row["Incremental Volume per Cooler (HL)"]), 1.0)
        revised_row["Execution Readiness Score"] = st.slider("Revised Execution Readiness", 1, 5, int(original_row["Execution Readiness Score"]), 1)

    base_result = calculate_market(pd.Series(original_row))
    revised_result = calculate_market(pd.Series(revised_row))

    st.markdown("### Impact summary")
    c1, c2, c3, c4 = st.columns(4)
    with c1:
        st.metric("Investment Score", f"{revised_result['Final Investment Score']:.1f}", f"{revised_result['Final Investment Score'] - base_result['Final Investment Score']:+.1f}")
    with c2:
        st.metric("Decision", revised_result["Recommendation"], revised_result["Recommendation"].replace(" - ", " "))
    with c3:
        st.metric("Recommended CAPEX", fmt_money(revised_result["Recommended CAPEX"]), fmt_money(revised_result["Recommended CAPEX"] - base_result["Recommended CAPEX"]))
    with c4:
        st.metric("Expected EBITDA", fmt_money(revised_result["Expected Incremental EBITDA"]), fmt_money(revised_result["Expected Incremental EBITDA"] - base_result["Expected Incremental EBITDA"]))

    comparison = pd.DataFrame({
        "Metric": ["Investment Score", "Opportunity Score", "Return Score", "Risk Score", "Recommended CAPEX", "Recommended Coolers", "Expected EBITDA", "Estimated ROI"],
        "Base": [base_result["Final Investment Score"], base_result["Opportunity Score"], base_result["Return Score"], base_result["Risk Score"], base_result["Recommended CAPEX"], base_result["Recommended Coolers"], base_result["Expected Incremental EBITDA"], base_result["Estimated ROI"]],
        "Revised": [revised_result["Final Investment Score"], revised_result["Opportunity Score"], revised_result["Return Score"], revised_result["Risk Score"], revised_result["Recommended CAPEX"], revised_result["Recommended Coolers"], revised_result["Expected Incremental EBITDA"], revised_result["Estimated ROI"]],
    })
    comparison["Change"] = comparison["Revised"] - comparison["Base"]
    st.dataframe(comparison, use_container_width=True, hide_index=True)

    fig = go.Figure()
    fig.add_trace(go.Bar(name="Base", x=comparison["Metric"], y=comparison["Base"]))
    fig.add_trace(go.Bar(name="Revised", x=comparison["Metric"], y=comparison["Revised"]))
    fig.update_layout(barmode="group", title="Base vs Revised Scenario", plot_bgcolor="white", paper_bgcolor="white", title_font=dict(size=18, color="#071D49"))
    st.plotly_chart(fig, use_container_width=True)

    st.markdown("### Revised AI Executive Recommendation")
    st.markdown(f"<div class='insight-box'>{executive_summary(revised_row, revised_result)}</div>", unsafe_allow_html=True)

# -----------------------------
# Methodology
# -----------------------------
elif page == "Methodology":
    st.subheader("Transparent methodology")
    st.markdown(
        """
        This tool uses a standardized global framework to evaluate cooler CAPEX opportunities across three pillars: Opportunity, Return and Risk.
        It is designed for simulation and prioritization, not for statutory reporting or final investment approval.
        """
    )

    with st.expander("1. Inputs", expanded=True):
        st.markdown(
            """
            **Market information**: Zone and Country.  
            **Opportunity KPIs**: cooler coverage, cold availability, numeric distribution, zero-sales outlets, market share, volume growth, revenue growth and strategic priority.  
            **Return KPIs**: cost per cooler, maintenance cost, incremental volume per cooler, net revenue per HL, EBITDA per HL, ROI and payback.  
            **Risk KPIs**: historical impairment, cooler loss/theft, outlet churn and execution readiness.  
            **Investment constraints**: available budget, maximum coolers and strategic zone weighting.
            """
        )

    with st.expander("2. Scoring methodology", expanded=True):
        st.markdown(
            """
            **Opportunity Score, 0 to 100**  
            Measures growth potential based on coverage gaps, cold availability gaps, numeric distribution gaps, zero-sales opportunity, market share headroom, volume growth, revenue growth and strategic priority.

            **Return Score, 0 to 100**  
            Measures financial attractiveness based on incremental volume, incremental revenue, incremental EBITDA, cost per cooler, maintenance cost, ROI and payback.

            **Risk Score, 0 to 100**  
            Measures downside exposure. Higher risk score means higher exposure. It considers historical impairment, cooler loss/theft, outlet churn, execution readiness risk and payback risk.

            **Final Investment Score**  
            The model calculates:  
            `Opportunity Score x 40% + Return Score x 40% - Risk Score x 20%`  
            It then normalizes the result onto a 0 to 100 scale for leadership interpretation.
            """
        )

    with st.expander("3. Recommendation logic", expanded=True):
        st.markdown(
            """
            **Green: GO - INVEST**  
            Score >= 80. Allocate approximately 80% to 100% of feasible investment.

            **Yellow: SELECTIVE INVEST**  
            Score >= 65 and < 80. Allocate approximately 40% to 70% to the strongest outlets.

            **Orange: HOLD / REASSESS**  
            Score >= 50 and < 65. Allocate 0% to 25%, typically for pilots or controlled tests.

            **Red: NO GO**  
            Score < 50. Allocate 0% under current assumptions.
            """
        )

    with st.expander("4. Allocation engine", expanded=True):
        st.markdown(
            """
            The portfolio allocation engine distributes a global budget using a weighted prioritization model. Markets receive higher allocation when they have:

            - Higher final investment score
            - Higher ROI
            - Lower risk
            - Higher strategic zone weighting

            The engine then converts recommended CAPEX into cooler allocation using cost per cooler and maximum cooler availability constraints.
            """
        )

    with st.expander("5. Governance notes", expanded=False):
        st.markdown(
            """
            This prototype is a decision-support tool. A production-grade version should include:

            - Official ABI data sources
            - Zone-approved KPI definitions
            - Outlet-level profitability and cooler tracking
            - Post-investment performance measurement
            - Approval workflows and audit trail
            - Version control for assumptions and scenarios
            """
        )

st.markdown(
    "<div class='footer-note'>Prototype built for leadership simulation. Add official logo at assets/abi_logo.png before final presentation.</div>",
    unsafe_allow_html=True,
)
