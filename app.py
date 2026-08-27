from __future__ import annotations

from html import escape

import altair as alt
import pandas as pd
import streamlit as st

from instanter_assets.finance_model import AssetAssumption, ModelInputs, build_assets_model
from instanter_assets.reporting import build_asset_report_pdf
from instanter_assets.storage import (
    dependencies_available,
    engine_from_url,
    list_scenarios,
    load_scenario,
    load_scenario_pdf,
    next_scenario_number,
    save_scenario,
    update_scenario_name,
)


SCENARIO_COLORS = ["#4b5563", "#0f766e", "#c2410c", "#2563eb", "#9333ea", "#ca8a04", "#be123c", "#0891b2"]


st.set_page_config(
    page_title="INSTANTER ASSETS | The Fixed Asset Investment Decision Tool",
    layout="wide",
)


CUSTOM_CSS = """
<style>
:root {
  --primary: #102a43;
  --accent: #0f8b78;
  --accent-strong: #0f766e;
  --gold: #d99a22;
  --ink: #111827;
  --muted: #64748b;
  --soft: #f6f8fb;
  --surface: #ffffff;
  --line: #dde5ec;
}
.stApp {
  background:
    linear-gradient(180deg, #ffffff 0%, #f7fafc 44%, #f3f6f8 100%);
}
.main .block-container {
  padding-top: 2.4rem;
  padding-bottom: 3rem;
  max-width: 1320px;
}
section[data-testid="stSidebar"] {
  width: 455px !important;
  background: #edf1f5;
  border-right: 1px solid #d7e0e7;
}
section[data-testid="stSidebar"] > div:first-child {
  width: 455px !important;
  padding-top: 1.5rem;
}
section[data-testid="stSidebar"] details {
  background: #ffffff;
  border: 1px solid #d6dee6;
  border-radius: 10px;
  box-shadow: 0 10px 28px rgba(16, 42, 67, 0.06);
  overflow: hidden;
}
section[data-testid="stSidebar"] details summary {
  font-weight: 760;
  color: var(--ink);
}
section[data-testid="stSidebar"] hr {
  border-color: #d8e0e7;
  margin: 1.45rem 0;
}
div[data-testid="stNumberInput"] input,
div[data-testid="stTextInput"] input {
  border-radius: 9px;
  border-color: #dce4ea;
  background: #ffffff;
}
div[data-testid="stButton"] button,
div[data-testid="stDownloadButton"] button {
  border-radius: 9px;
  min-height: 2.7rem;
  font-weight: 760;
}
div[data-testid="stButton"] button[kind="primary"] {
  background: var(--accent-strong);
  border-color: var(--accent-strong);
}
div[data-testid="stMetric"] {
  background: var(--surface);
  border: 1px solid var(--line);
  border-radius: 8px;
  padding: 1rem 1rem 0.85rem;
  box-shadow: 0 1px 2px rgba(20, 40, 55, 0.06);
}
h1, h2, h3 {
  color: var(--ink);
  letter-spacing: 0;
}
.hero {
  position: relative;
  border: 1px solid #dbe5ec;
  border-radius: 14px;
  padding: 2rem 2.2rem;
  margin-bottom: 1.45rem;
  overflow: hidden;
  background:
    linear-gradient(135deg, rgba(15, 139, 120, 0.12) 0%, rgba(255, 255, 255, 0.94) 42%, rgba(246, 248, 251, 0.98) 100%);
  box-shadow: 0 18px 45px rgba(16, 42, 67, 0.08);
}
.hero-title {
  max-width: 880px;
  font-size: 2.55rem;
  line-height: 1.08;
  font-weight: 820;
  color: var(--ink);
}
.hero-subtitle {
  max-width: 820px;
  color: var(--muted);
  font-size: 1.03rem;
  line-height: 1.5;
  margin-top: 0.75rem;
}
.hero-eyebrow {
  display: inline-flex;
  align-items: center;
  gap: 0.45rem;
  margin-bottom: 0.8rem;
  color: var(--accent-strong);
  font-size: 0.78rem;
  font-weight: 850;
  letter-spacing: 0.12em;
  text-transform: uppercase;
}
.brand-mark {
  position: absolute;
  top: 1.6rem;
  right: 2rem;
  display: flex;
  align-items: center;
  gap: 0.55rem;
  color: var(--accent-strong);
  font-weight: 800;
  letter-spacing: 0.06em;
}
.brand-mark svg {
  width: 62px;
  height: 62px;
}
.metric-card {
  background: #ffffff;
  border: 1px solid var(--line);
  border-radius: 12px;
  padding: 1.15rem 1.2rem;
  box-shadow: 0 12px 30px rgba(16, 42, 67, 0.07);
  min-height: 118px;
}
.metric-label {
  color: var(--muted);
  font-size: 0.86rem;
  font-weight: 760;
  margin-bottom: 0.7rem;
}
.metric-value {
  color: var(--ink);
  font-size: 2rem;
  line-height: 1.1;
  font-weight: 820;
}
.section-title {
  margin: 1.65rem 0 0.85rem;
  color: var(--ink);
  font-size: 1.75rem;
  line-height: 1.15;
  font-weight: 820;
}
.recommendation {
  background: #eef8f7;
  border: 1px solid #b9e4de;
  border-radius: 12px;
  padding: 1.25rem 1.35rem;
  min-height: 245px;
  box-shadow: 0 14px 34px rgba(15, 118, 110, 0.10);
}
.recommendation.warning {
  background: #fdf3e3;
  border: 1px solid #f0c465;
}
.insight-card {
  background: #ffffff;
  border: 1px solid var(--line);
  border-radius: 12px;
  padding: 1.25rem 1.35rem;
  min-height: 245px;
  box-shadow: 0 12px 30px rgba(16, 42, 67, 0.06);
}
.insight-flag {
  display: inline-block;
  margin-top: 0.7rem;
  padding: 0.2rem 0.55rem;
  border-radius: 4px;
  background: #f0c465;
  color: #4a3200;
  font-weight: 780;
  font-size: 0.75rem;
  letter-spacing: 0.03em;
  text-transform: uppercase;
}
.insight-title {
  color: var(--ink);
  font-weight: 820;
  font-size: 1.05rem;
  margin-bottom: 0.85rem;
}
.insight-metric {
  color: var(--accent-strong);
  font-size: 2.05rem;
  line-height: 1.15;
  font-weight: 850;
  margin-bottom: 0.8rem;
}
.insight-body {
  color: var(--muted);
  font-size: 0.95rem;
  line-height: 1.45;
}
div[data-testid="stDataFrame"] {
  border: 1px solid var(--line);
  border-radius: 12px;
  overflow: hidden;
  box-shadow: 0 10px 26px rgba(16, 42, 67, 0.05);
}
button[data-baseweb="tab"] {
  font-weight: 760;
}
@media (max-width: 900px) {
  .hero {
    padding: 1.4rem;
  }
  .hero-title {
    font-size: 2rem;
  }
  .brand-mark {
    position: static;
    margin-bottom: 1rem;
  }
}
</style>
"""


def usd(value: float) -> str:
    return f"${value:,.0f}"


def pct(value: float | None) -> str:
    if value is None or pd.isna(value):
        return "n/a"
    return f"{value:.1%}"


def payback_label(value: float | None) -> str:
    if value is None or pd.isna(value):
        return "n/a"
    return f"{value:.1f} years"


def pi_label(value: float | None) -> str:
    if value is None or pd.isna(value):
        return "n/a"
    return f"{value:.2f}x"


def metric_card(label: str, value: str) -> str:
    return f"""
<div class="metric-card">
  <div class="metric-label">{escape(label)}</div>
  <div class="metric-value">{escape(value)}</div>
</div>
"""


def insight_card(card: dict[str, str], highlighted: bool = False) -> str:
    card_class = "recommendation warning" if card.get("warning") else "recommendation" if highlighted else "insight-card"
    flag_html = '<div class="insight-flag">Still loses money</div>' if card.get("warning") else ""
    return f"""
<div class="{card_class}">
  <div class="insight-title">{escape(card["title"])}</div>
  <div class="insight-metric">{escape(card["metric"])}</div>
  <div class="insight-body">{escape(card["body"])}</div>
  {flag_html}
</div>
"""


def asset_label(index: int) -> str:
    return f"Asset {chr(ord('A') + index)}"


def database_url_from_secrets() -> str | None:
    try:
        connections = st.secrets.get("connections", {})
        neon = connections.get("neon", {})
        return neon.get("url")
    except Exception:
        return None


@st.cache_resource(show_spinner=False)
def cached_database_engine(database_url: str):
    return engine_from_url(database_url)


def scenario_file_name(scenario_name: str) -> str:
    safe = "".join(char.lower() if char.isalnum() else "_" for char in scenario_name).strip("_")
    return f"instanter_assets_{safe or 'scenario'}.pdf"


def scenario_display_name(scenario_number: int | None, scenario_name: str) -> str:
    if scenario_number is None:
        return scenario_name
    default_name = f"Scenario {scenario_number}"
    if scenario_name.strip() == default_name:
        return default_name
    return scenario_name


def current_scenario_payload(asset_names: list[str]) -> dict[str, object]:
    return {
        "horizon_years": st.session_state.get("horizon_years", 5),
        "discount_rate_pct": st.session_state.get("discount_rate_pct", 10.0),
        "tax_rate_pct": st.session_state.get("tax_rate_pct", 25.0),
        "asset_count": len(asset_names),
        "assets": {
            asset_key: {
                "display_name": st.session_state.get(f"{asset_key}_display_name", ""),
                "purchase_price": st.session_state.get(f"{asset_key}_purchase_price", 100_000.0),
                "implementation_cost": st.session_state.get(f"{asset_key}_implementation_cost", 0.0),
                "useful_life_years": st.session_state.get(f"{asset_key}_useful_life_years", 5),
                "annual_revenue_uplift": st.session_state.get(f"{asset_key}_annual_revenue_uplift", 40_000.0),
                "annual_cost_savings": st.session_state.get(f"{asset_key}_annual_cost_savings", 15_000.0),
                "annual_maintenance_cost": st.session_state.get(f"{asset_key}_annual_maintenance_cost", 8_000.0),
                "residual_value": st.session_state.get(f"{asset_key}_residual_value", 10_000.0),
            }
            for asset_key in asset_names
        },
    }


def apply_scenario_payload(payload: dict[str, object]) -> None:
    for key in ["horizon_years", "discount_rate_pct", "tax_rate_pct", "asset_count", "analysis_name"]:
        if key in payload:
            st.session_state[key] = payload[key]

    if "scenario_name" in payload:
        st.session_state["analysis_name"] = payload["scenario_name"]

    assets = payload.get("assets", {})
    if isinstance(assets, dict):
        for asset_key, values in assets.items():
            if not isinstance(values, dict):
                continue
            mapping = {
                "display_name": f"{asset_key}_display_name",
                "purchase_price": f"{asset_key}_purchase_price",
                "implementation_cost": f"{asset_key}_implementation_cost",
                "useful_life_years": f"{asset_key}_useful_life_years",
                "annual_revenue_uplift": f"{asset_key}_annual_revenue_uplift",
                "annual_cost_savings": f"{asset_key}_annual_cost_savings",
                "annual_maintenance_cost": f"{asset_key}_annual_maintenance_cost",
                "residual_value": f"{asset_key}_residual_value",
            }
            for source_key, state_key in mapping.items():
                if source_key in values:
                    st.session_state[state_key] = values[source_key]


def insight_cards(
    comparison: pd.DataFrame,
    recommendation: dict[str, float | str],
    discount_rate_pct: float,
) -> list[dict[str, str]]:
    winner = str(recommendation["winner"])
    runner_up = str(recommendation["runner_up"])
    winner_row = comparison.iloc[0] if not comparison.empty else None
    roi_text = "n/a" if winner_row is None else pct(winner_row["roi"])
    payback_text = "n/a" if winner_row is None else payback_label(winner_row["payback_year"])
    profit_per_dollar = None if winner_row is None or pd.isna(winner_row["roi"]) else float(winner_row["roi"])
    meets_required_return = bool(recommendation.get("meets_required_return", True))

    if winner_row is None:
        recommendation_body = "No assets to compare yet."
    elif meets_required_return:
        recommendation_body = (
            f"Based on the current assumptions, {winner} is the best purchase option. "
            "It leaves the highest amount of value after the purchase cost, yearly costs, "
            "taxes, and expected resale value are considered."
        )
    else:
        recommendation_body = (
            f"{winner} is the best option among the assets compared, but it still loses "
            f"money under the current assumptions ({usd(float(winner_row['npv']))}). "
            "In this scenario, buying nothing may be better than choosing any of these assets."
        )

    return [
        {
            "title": "Investment Recommendation",
            "metric": winner,
            "body": recommendation_body,
            "warning": not meets_required_return,
        },
        {
            "title": "Financial Impact",
            "metric": usd(float(recommendation.get("npv_gap", 0.0))),
            "body": (
                f"Compared with {runner_up}, the recommended asset creates this much more "
                "value over the selected period after purchase cost, yearly benefits, yearly "
                "costs, taxes, and resale value."
            ),
        },
        {
            "title": "Payback & Return",
            "metric": f"{roi_text} ROI",
            "body": (
                "This means the asset is expected to generate profit equal to "
                f"{roi_text} of what it costs. For every $1 invested, it is expected "
                f"to create about ${profit_per_dollar:.2f} in extra profit. The initial "
                f"investment is estimated to be recovered in about {payback_text}."
                if profit_per_dollar is not None
                else f"Add an initial investment to calculate return. The initial investment is estimated to be recovered in about {payback_text}."
            ),
        },
    ]


def chart_line(df: pd.DataFrame, metric: str, title: str, value_title: str) -> alt.Chart:
    asset_order = sorted(df["asset_short"].unique())
    return (
        alt.Chart(df)
        .mark_line(point=True, strokeWidth=3)
        .encode(
            x=alt.X("year_label:N", title=None, sort=alt.SortField("year", order="ascending")),
            y=alt.Y(f"{metric}:Q", title=value_title),
            color=alt.Color(
                "asset_short:N",
                title="Asset",
                scale=alt.Scale(domain=asset_order, range=SCENARIO_COLORS[: len(asset_order)]),
            ),
            tooltip=[
                alt.Tooltip("asset:N", title="Asset"),
                alt.Tooltip("year_label:N", title="Year"),
                alt.Tooltip(f"{metric}:Q", title=value_title, format=",.0f"),
            ],
        )
        .properties(height=320, title=title)
    )


def bar_chart(df: pd.DataFrame, metric: str, title: str, value_title: str, fmt: str) -> alt.Chart:
    return (
        alt.Chart(df)
        .mark_bar(cornerRadiusTopLeft=4, cornerRadiusTopRight=4)
        .encode(
            x=alt.X("asset_short:N", title=None, sort=None),
            y=alt.Y(f"{metric}:Q", title=value_title),
            color=alt.Color("asset_short:N", legend=None, scale=alt.Scale(scheme="tableau10")),
            tooltip=[
                alt.Tooltip("asset:N", title="Asset"),
                alt.Tooltip(f"{metric}:Q", title=value_title, format=fmt),
            ],
        )
        .properties(height=300, title=title)
    )


st.markdown(CUSTOM_CSS, unsafe_allow_html=True)

if "pending_scenario_payload" in st.session_state:
    pending_payload = st.session_state.pop("pending_scenario_payload")
    if isinstance(pending_payload, dict):
        apply_scenario_payload(pending_payload)

with st.sidebar:
    with st.expander("Actual Assumptions", expanded=True):
        st.subheader("Time Horizon (Years)")
        horizon_years = st.slider("Investment horizon", 1, 30, 5, 1, format="%d years", key="horizon_years")

        st.divider()
        st.subheader("Finance")
        discount_rate_pct = st.slider("Discount rate", 0.0, 30.0, 10.0, 0.5, format="%.1f%%", key="discount_rate_pct")
        tax_rate_pct = st.slider("Tax rate", 0.0, 50.0, 25.0, 1.0, format="%.0f%%", key="tax_rate_pct")

    st.divider()
    with st.expander("Assets Being Compared", expanded=True):
        st.subheader("How many assets?")
        asset_count = st.number_input("Assets being analyzed", 2, 8, 2, 1, key="asset_count")
        asset_keys = [asset_label(index) for index in range(int(asset_count))]
        default_names = {"Asset A": "Production Equipment", "Asset B": "Automation System"}

        assets: list[AssetAssumption] = []
        for asset_key in asset_keys:
            default_name = default_names.get(asset_key, "")
            with st.container(border=True):
                display_name = st.text_input(
                    f"{asset_key}: asset name",
                    value=default_name,
                    key=f"{asset_key}_display_name",
                    placeholder="Write asset name",
                )
                st.caption("Acquisition")
                purchase_price = st.number_input(
                    "Purchase price (USD)",
                    0.0,
                    50_000_000.0,
                    100_000.0 if asset_key == "Asset A" else 140_000.0,
                    10_000.0,
                    key=f"{asset_key}_purchase_price",
                )
                implementation_cost = st.number_input(
                    "Implementation cost (USD)",
                    0.0,
                    10_000_000.0,
                    0.0,
                    5_000.0,
                    key=f"{asset_key}_implementation_cost",
                )
                useful_life_years = st.slider(
                    "Useful life (years)",
                    1,
                    30,
                    5,
                    1,
                    key=f"{asset_key}_useful_life_years",
                )
                st.caption("Annual economics")
                annual_revenue_uplift = st.number_input(
                    "Annual revenue uplift (USD)",
                    0.0,
                    20_000_000.0,
                    40_000.0 if asset_key == "Asset A" else 55_000.0,
                    5_000.0,
                    key=f"{asset_key}_annual_revenue_uplift",
                )
                annual_cost_savings = st.number_input(
                    "Annual cost savings (USD)",
                    0.0,
                    20_000_000.0,
                    15_000.0 if asset_key == "Asset A" else 25_000.0,
                    5_000.0,
                    key=f"{asset_key}_annual_cost_savings",
                )
                annual_maintenance_cost = st.number_input(
                    "Annual maintenance cost (USD)",
                    0.0,
                    20_000_000.0,
                    8_000.0 if asset_key == "Asset A" else 15_000.0,
                    2_000.0,
                    key=f"{asset_key}_annual_maintenance_cost",
                )
                residual_value = st.number_input(
                    "Residual value at exit (USD)",
                    0.0,
                    50_000_000.0,
                    10_000.0 if asset_key == "Asset A" else 20_000.0,
                    5_000.0,
                    key=f"{asset_key}_residual_value",
                )

                assets.append(
                    AssetAssumption(
                        key=asset_key,
                        name=display_name or asset_key,
                        purchase_price=float(purchase_price),
                        implementation_cost=float(implementation_cost),
                        useful_life_years=int(useful_life_years),
                        annual_revenue_uplift=float(annual_revenue_uplift),
                        annual_cost_savings=float(annual_cost_savings),
                        annual_maintenance_cost=float(annual_maintenance_cost),
                        residual_value=float(residual_value),
                    )
                )

        st.text_input(
            "Analysis name",
            value="",
            placeholder="Example: Base case, automation option, conservative case",
            key="analysis_name",
        )
        if st.button("Run Analysis", type="primary", width="stretch"):
            st.session_state["run_analysis_requested"] = True

    st.divider()
    with st.expander("Database / Neon", expanded=False):
        database_url = database_url_from_secrets()
        if not dependencies_available():
            st.warning("Database packages are missing. Install requirements and restart Streamlit.")
        elif not database_url:
            st.warning("Neon is not configured yet. Add your database URL to `.streamlit/secrets.toml`.")
        else:
            try:
                engine = cached_database_engine(database_url)
                scenarios = list_scenarios(engine)
                st.success("Connected to Neon Postgres.")

                if scenarios:
                    scenario_options = {
                        f"{row['scenario_name']} - {row['created_at'].strftime('%Y-%m-%d %H:%M')}": row["id"]
                        for row in scenarios
                    }
                    selected_scenario = st.selectbox(
                        "Load saved scenario",
                        list(scenario_options.keys()),
                        key="selected_scenario",
                    )
                    if st.button("Load selected scenario", width="stretch"):
                        payload = load_scenario(engine, int(scenario_options[selected_scenario]))
                        if payload:
                            st.session_state["pending_scenario_payload"] = payload
                            st.success("Scenario loaded.")
                            st.rerun()
                else:
                    st.info("No saved scenarios yet.")
            except Exception as exc:
                st.error(f"Could not connect to Neon: {exc}")


st.markdown(
    """
<div class="hero">
  <div class="brand-mark" aria-label="Instanter Assets logo">
    <svg viewBox="0 0 64 64" role="img" aria-hidden="true" focusable="false">
      <g transform="rotate(180 32 32)">
        <path d="M24 3 48 24 38 24 48 61 16 32 28 32 24 3Z" fill="#10b981"/>
        <path d="M31 9 37 29 28 29 39 53" fill="none" stroke="#ffffff" stroke-width="4.2" stroke-linecap="square" stroke-linejoin="miter"/>
      </g>
    </svg>
    <span>INSTANTER ASSETS</span>
  </div>
  <div class="hero-eyebrow">Capital allocation simulator</div>
  <div class="hero-title">The Fixed Asset Investment Decision Tool</div>
  <div class="hero-subtitle">
    Compare acquisition alternatives through NPV, cash flow, ROI, IRR, profitability index and payback.
  </div>
</div>
""",
    unsafe_allow_html=True,
)


inputs = ModelInputs(
    horizon_years=int(horizon_years),
    discount_rate=float(discount_rate_pct) / 100.0,
    tax_rate=float(tax_rate_pct) / 100.0,
)
model = build_assets_model(inputs, assets)
comparison = model["comparison"].copy()
recommendation = model["recommendation"]
insights = insight_cards(comparison, recommendation, float(discount_rate_pct))

cash_flow_rows = []
for asset_key, df in model["cash_flows"].items():
    display = next((asset.name for asset in assets if asset.key == asset_key), asset_key)
    asset_df = df.copy()
    asset_df["asset_short"] = asset_key
    asset_df["asset"] = f"{asset_key}: {display}"
    cash_flow_rows.append(asset_df)
cash_flow_plot = pd.concat(cash_flow_rows, ignore_index=True)
cash_flow_plot["year_label"] = "Year " + cash_flow_plot["year"].astype(str)

chart_metrics = comparison.copy()
chart_metrics["asset_short"] = chart_metrics["asset"].str.extract(r"^(Asset [A-Z])")
chart_metrics["roi_percent"] = pd.to_numeric(chart_metrics["roi"], errors="coerce").fillna(0.0) * 100
payback_chart_metrics = chart_metrics.dropna(subset=["payback_year"])

if "generated_scenarios" not in st.session_state:
    st.session_state["generated_scenarios"] = []

if st.session_state.pop("run_analysis_requested", False):
    database_url = database_url_from_secrets()
    engine = None
    if database_url and dependencies_available():
        try:
            engine = cached_database_engine(database_url)
        except Exception:
            engine = None
    scenario_number = next_scenario_number(engine) if engine is not None else len(st.session_state["generated_scenarios"]) + 1
    entered_name = str(st.session_state.get("analysis_name", "")).strip()
    scenario_name = entered_name or f"Scenario {scenario_number}"
    payload = current_scenario_payload(asset_keys)
    payload["scenario_number"] = scenario_number
    payload["scenario_name"] = scenario_name
    pdf_bytes = build_asset_report_pdf(
        scenario_name=scenario_name,
        assumptions=payload,
        insights=insights,
        comparison=comparison,
        yearly_plot=cash_flow_plot,
    )
    if engine is not None:
        try:
            save_scenario(engine, scenario_name, payload, scenario_number=scenario_number, pdf_file=pdf_bytes)
            st.toast(f"{scenario_name} saved to Neon with PDF.")
        except Exception:
            st.warning(f"{scenario_name} was generated, but Neon could not save it.")
    st.session_state["generated_scenarios"].insert(0, {"scenario_number": scenario_number, "scenario_name": scenario_name, "pdf_file": pdf_bytes})

top_metrics = comparison.head(4)
metric_columns = st.columns(len(top_metrics))
for column, (_, row) in zip(metric_columns, top_metrics.iterrows()):
    asset_short = str(row["asset"]).split(":")[0]
    with column:
        st.markdown(metric_card(f"{asset_short} NPV", usd(float(row["npv"]))), unsafe_allow_html=True)

st.markdown('<div class="section-title">Summary Findings & Insights</div>', unsafe_allow_html=True)
insight_columns = st.columns(3)
with insight_columns[0]:
    st.markdown(insight_card(insights[0], highlighted=True), unsafe_allow_html=True)
for column, card in zip(insight_columns[1:], insights[1:]):
    with column:
        st.markdown(insight_card(card), unsafe_allow_html=True)

st.markdown('<div class="section-title">Comparative KPIs</div>', unsafe_allow_html=True)
kpi_table = comparison.copy()
kpi_table["initial_investment"] = kpi_table["initial_investment"].map(usd)
kpi_table["total_cash_benefit"] = kpi_table["total_cash_benefit"].map(usd)
kpi_table["npv"] = kpi_table["npv"].map(usd)
kpi_table["net_value"] = kpi_table["net_value"].map(usd)
kpi_table["roi"] = kpi_table["roi"].map(pct)
kpi_table["irr"] = kpi_table["irr"].map(pct)
kpi_table["profitability_index"] = kpi_table["profitability_index"].map(pi_label)
kpi_table["payback_year"] = kpi_table["payback_year"].map(payback_label)
kpi_table = kpi_table.rename(
    columns={
        "asset": "Asset",
        "initial_investment": "Initial investment",
        "total_cash_benefit": "Total cash benefit",
        "npv": "NPV",
        "net_value": "Net value",
        "roi": "ROI",
        "irr": "IRR",
        "profitability_index": "PI",
        "payback_year": "Payback",
    }
)
st.dataframe(
    kpi_table[["Asset", "Initial investment", "Total cash benefit", "NPV", "Net value", "ROI", "IRR", "PI", "Payback"]],
    width="stretch",
    hide_index=True,
)

tab_cash, tab_cumulative, tab_npv, tab_roi, tab_payback = st.tabs(
    ["Cash Flow", "Cumulative Cash Flow", "NPV", "ROI", "Payback"]
)
with tab_cash:
    st.altair_chart(chart_line(cash_flow_plot, "free_cash_flow", "Annual Free Cash Flow", "Free Cash Flow"), use_container_width=True)
with tab_cumulative:
    st.altair_chart(chart_line(cash_flow_plot, "cumulative_cash_flow", "Cumulative Cash Flow", "Cumulative Cash Flow"), use_container_width=True)
with tab_npv:
    st.altair_chart(bar_chart(chart_metrics, "npv", "NPV by Asset", "NPV", "$,.0f"), use_container_width=True)
with tab_roi:
    st.altair_chart(bar_chart(chart_metrics, "roi_percent", "ROI by Asset", "ROI", ",.1f"), use_container_width=True)
with tab_payback:
    if not payback_chart_metrics.empty:
        st.altair_chart(bar_chart(payback_chart_metrics, "payback_year", "Payback by Asset", "Payback Years", ",.1f"), use_container_width=True)
    else:
        st.info("No asset reaches payback within the selected horizon.")

st.subheader("Run Analysis History")
database_url = database_url_from_secrets()
db_scenarios = []
db_engine = None
if database_url and dependencies_available():
    try:
        db_engine = cached_database_engine(database_url)
        db_scenarios = list_scenarios(db_engine, limit=100)
    except Exception:
        db_scenarios = []

if db_scenarios:
    st.caption("All generated asset scenarios saved in Neon/Postgres")
    for row in db_scenarios:
        scenario_number = row.get("scenario_number")
        if scenario_number is None:
            scenario_number = row["id"]
        cols = st.columns([1.8, 0.9, 0.7, 1])
        with cols[0]:
            edited_name = st.text_input(
                "Scenario name",
                value=scenario_display_name(int(scenario_number), str(row["scenario_name"])),
                key=f"db_scenario_name_{row['id']}",
                label_visibility="collapsed",
            )
        with cols[1]:
            st.caption(row["created_at"].strftime("%Y-%m-%d %H:%M"))
        with cols[2]:
            if st.button("Save name", key=f"save_name_db_{row['id']}", width="stretch"):
                clean_name = edited_name.strip()
                if clean_name:
                    try:
                        update_scenario_name(db_engine, int(row["id"]), clean_name)
                        st.success("Scenario name updated.")
                        st.rerun()
                    except Exception as exc:
                        st.error(f"Could not update scenario name: {exc}")
                else:
                    st.warning("Add a scenario name before saving.")
        with cols[3]:
            pdf_bytes = load_scenario_pdf(db_engine, int(row["id"])) if db_engine and row.get("has_pdf") else None
            if pdf_bytes:
                st.download_button(
                    "Download PDF",
                    data=pdf_bytes,
                    file_name=scenario_file_name(str(row["scenario_name"])),
                    mime="application/pdf",
                    key=f"download_db_{row['id']}",
                    width="stretch",
                )
elif st.session_state["generated_scenarios"]:
    st.caption("Generated in this session. Configure Neon to persist history after restart.")
    for scenario in st.session_state["generated_scenarios"]:
        cols = st.columns([1.8, 0.9, 0.7, 1])
        with cols[0]:
            edited_name = st.text_input(
                "Scenario name",
                value=scenario_display_name(int(scenario["scenario_number"]), str(scenario["scenario_name"])),
                key=f"local_scenario_name_{scenario['scenario_number']}",
                label_visibility="collapsed",
            )
        with cols[1]:
            st.caption("Current session")
        with cols[2]:
            if st.button("Save name", key=f"save_name_local_{scenario['scenario_number']}", width="stretch"):
                clean_name = edited_name.strip()
                if clean_name:
                    scenario["scenario_name"] = clean_name
                    st.success("Scenario name updated for this session.")
                    st.rerun()
                else:
                    st.warning("Add a scenario name before saving.")
        with cols[3]:
            st.download_button(
                "Download PDF",
                data=scenario["pdf_file"],
                file_name=scenario_file_name(str(scenario["scenario_name"])),
                mime="application/pdf",
                key=f"download_session_{scenario['scenario_number']}",
                width="stretch",
            )
else:
    st.caption("No Run Analysis scenarios generated yet.")
