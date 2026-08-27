from __future__ import annotations

from dataclasses import dataclass

import pandas as pd


@dataclass(frozen=True)
class ModelInputs:
    horizon_years: int = 5
    discount_rate: float = 0.10
    tax_rate: float = 0.25


@dataclass(frozen=True)
class AssetAssumption:
    key: str
    name: str
    purchase_price: float = 100_000.0
    useful_life_years: int = 5
    annual_revenue_uplift: float = 40_000.0
    annual_cost_savings: float = 15_000.0
    annual_maintenance_cost: float = 8_000.0
    residual_value: float = 10_000.0
    implementation_cost: float = 0.0


def asset_cash_flow(inputs: ModelInputs, asset: AssetAssumption) -> pd.DataFrame:
    """Simulate a fixed asset's cash flows over the selected analysis horizon.

    Depreciation is always spread over the asset's own useful_life_years - it is
    never compressed or stretched to fit whatever horizon happens to be selected
    in the sidebar, since the depreciation schedule is a property of the asset,
    not of how many years an analyst chooses to look at. Its depreciable base
    includes the implementation cost together with the purchase price, since both
    are capitalized costs of bringing the asset into service.

    The asset only contributes revenue uplift, cost savings, and maintenance cost
    while it is actually in service, i.e. for min(useful_life_years, horizon_years)
    years. It is "disposed of" (the residual value is recovered) at that point:

    - If useful_life_years <= horizon_years, the asset is fully depreciated down to
      its residual value by the time it is disposed of, so there is no gain or
      loss on disposal.
    - If horizon_years < useful_life_years, the analysis window ends before the
      asset's natural retirement. No reinvestment is assumed to replace it. The
      stated residual value is treated as the analyst's best estimate of what
      would be recovered if the asset were disposed of at that point; this model
      does not separately compute a taxable gain or loss versus the asset's
      remaining (higher) book value at that time - treat it as an approximation
      for early-exit scenarios, not a precise disposal-tax calculation.

    Once the asset is disposed of, no reinvestment is assumed: nothing further
    happens for any remaining years of the horizon (no revenue uplift, cost
    savings, maintenance cost, depreciation, or additional residual value) - a
    3-year-life asset analyzed over a 6-year horizon does not keep generating
    benefits for free in years 4-6.
    """
    useful_life = max(1, asset.useful_life_years)
    service_years = min(useful_life, inputs.horizon_years)
    depreciable_base = max(0.0, (asset.purchase_price + asset.implementation_cost) - asset.residual_value)
    annual_depreciation = depreciable_base / useful_life
    initial_investment = asset.purchase_price + asset.implementation_cost

    rows: list[dict[str, float | int]] = [
        {
            "year": 0,
            "revenue_uplift": 0.0,
            "cost_savings": 0.0,
            "maintenance_cost": 0.0,
            "depreciation": 0.0,
            "taxable_income": 0.0,
            "tax": 0.0,
            "residual_value": 0.0,
            "free_cash_flow": -initial_investment,
            "discount_factor": 1.0,
            "discounted_cash_flow": -initial_investment,
        }
    ]

    for year in range(1, inputs.horizon_years + 1):
        discount_factor = 1.0 / ((1.0 + inputs.discount_rate) ** year)

        if year <= service_years:
            revenue_uplift = asset.annual_revenue_uplift
            cost_savings = asset.annual_cost_savings
            maintenance_cost = asset.annual_maintenance_cost
            depreciation = annual_depreciation
            gross_benefit = revenue_uplift + cost_savings
            taxable_income = gross_benefit - maintenance_cost - depreciation
            tax = max(0.0, taxable_income * inputs.tax_rate)
            residual = asset.residual_value if year == service_years else 0.0
            free_cash_flow = gross_benefit - maintenance_cost - tax + residual
        else:
            # Asset already disposed of at 'service_years'; no reinvestment assumed.
            revenue_uplift = 0.0
            cost_savings = 0.0
            maintenance_cost = 0.0
            depreciation = 0.0
            taxable_income = 0.0
            tax = 0.0
            residual = 0.0
            free_cash_flow = 0.0

        rows.append(
            {
                "year": year,
                "revenue_uplift": revenue_uplift,
                "cost_savings": cost_savings,
                "maintenance_cost": maintenance_cost,
                "depreciation": depreciation,
                "taxable_income": taxable_income,
                "tax": tax,
                "residual_value": residual,
                "free_cash_flow": free_cash_flow,
                "discount_factor": discount_factor,
                "discounted_cash_flow": free_cash_flow * discount_factor,
            }
        )

    df = pd.DataFrame(rows)
    df["cumulative_cash_flow"] = df["free_cash_flow"].cumsum()
    df["cumulative_discounted_cash_flow"] = df["discounted_cash_flow"].cumsum()
    return df


def _irr(cash_flows: list[float]) -> float | None:
    """Estimate the internal rate of return for a series of yearly cash flows
    (index 0 = year 0) by bisection. Returns None if no sign change is found in
    the searched range (e.g. the investment never turns a profit, or there is no
    initial outflow to look for a break-even rate against)."""

    def npv_at(rate: float) -> float:
        return sum(cf / ((1.0 + rate) ** period) for period, cf in enumerate(cash_flows))

    low, high = -0.99, 10.0
    f_low, f_high = npv_at(low), npv_at(high)
    if f_low == 0:
        return low
    if f_high == 0:
        return high
    if f_low * f_high > 0:
        return None

    for _ in range(200):
        mid = (low + high) / 2.0
        f_mid = npv_at(mid)
        if abs(f_mid) < 1e-6:
            return mid
        if f_low * f_mid < 0:
            high, f_high = mid, f_mid
        else:
            low, f_low = mid, f_mid
    return (low + high) / 2.0


def payback_year(cash_flows: pd.Series) -> float | None:
    cumulative = cash_flows.cumsum()
    if cumulative.iloc[-1] < 0:
        return None
    for index in range(1, len(cumulative)):
        if cumulative.iloc[index] >= 0:
            previous = cumulative.iloc[index - 1]
            current_flow = cash_flows.iloc[index]
            if current_flow <= 0:
                return float(index)
            fraction = abs(previous) / current_flow
            return round((index - 1) + fraction, 2)
    return None


def asset_metrics(asset: AssetAssumption, cash_flow: pd.DataFrame) -> dict[str, float | str | None]:
    initial_investment = asset.purchase_price + asset.implementation_cost
    total_benefit = float(cash_flow.loc[cash_flow["year"] > 0, "free_cash_flow"].sum())
    npv = float(cash_flow["discounted_cash_flow"].sum())
    net_value = total_benefit - initial_investment
    roi = None if initial_investment <= 0 else net_value / initial_investment
    payback = payback_year(cash_flow["free_cash_flow"])
    irr = _irr(cash_flow["free_cash_flow"].tolist()) if initial_investment > 0 else None
    # Profitability Index: present value of future cash flows per dollar invested.
    # npv already nets out the (undiscounted) initial investment at year 0, so
    # adding it back recovers the PV of future cash flows alone.
    profitability_index = None if initial_investment <= 0 else (npv + initial_investment) / initial_investment

    return {
        "asset": f"{asset.key}: {asset.name}" if asset.name else asset.key,
        "initial_investment": initial_investment,
        "total_cash_benefit": total_benefit,
        "net_value": net_value,
        "npv": npv,
        "roi": roi,
        "irr": irr,
        "profitability_index": profitability_index,
        "payback_year": payback,
        "ending_cash_flow": float(cash_flow["cumulative_cash_flow"].iloc[-1]),
    }


def build_assets_model(
    inputs: ModelInputs,
    assets: list[AssetAssumption],
) -> dict[str, pd.DataFrame | dict[str, pd.DataFrame] | dict[str, float | str] | pd.DataFrame]:
    cash_flows: dict[str, pd.DataFrame] = {}
    metrics = []
    for asset in assets:
        df = asset_cash_flow(inputs, asset)
        cash_flows[asset.key] = df
        metrics.append(asset_metrics(asset, df))

    comparison = pd.DataFrame(metrics).sort_values("npv", ascending=False).reset_index(drop=True)
    return {
        "cash_flows": cash_flows,
        "comparison": comparison,
        "recommendation": recommend_assets(comparison),
    }


def recommend_assets(comparison: pd.DataFrame) -> dict[str, float | str | bool]:
    if comparison.empty:
        return {
            "winner": "n/a",
            "runner_up": "n/a",
            "npv_gap": 0.0,
            "meets_required_return": False,
            "reason": "no assets to compare",
        }

    winner = comparison.iloc[0]
    runner_up = comparison.iloc[1] if len(comparison) > 1 else None
    npv_gap = 0.0 if runner_up is None else float(winner["npv"]) - float(runner_up["npv"])
    # Being the best of the assets compared is not the same as being worth doing:
    # a positive NPV means the winner actually clears the discount rate used as the
    # required return. A negative NPV here means every option compared destroys
    # value at these assumptions, even the "recommended" one.
    meets_required_return = bool(float(winner["npv"]) > 0)
    return {
        "winner": str(winner["asset"]),
        "runner_up": "n/a" if runner_up is None else str(runner_up["asset"]),
        "npv_gap": npv_gap,
        "meets_required_return": meets_required_return,
        "reason": (
            "higher NPV after capex, operating cash flows, tax, and residual value. "
            "NPV ranks projects by total value created, not value per dollar invested - "
            "check IRR and the Profitability Index if the assets require very different "
            "amounts of capital."
        ),
    }
