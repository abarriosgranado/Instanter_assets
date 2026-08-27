# INSTANTER ASSETS | The Fixed Asset Investment Decision Tool

Streamlit portfolio app for comparing fixed asset acquisition alternatives.

The model evaluates each asset using:

- initial purchase price and implementation cost (both capitalized together into
  the depreciable base and the initial investment)
- annual revenue uplift
- annual cost savings
- annual maintenance cost
- useful life and straight-line depreciation
- tax impact
- residual value at exit
- NPV, net value, ROI, IRR, Profitability Index (PI), and payback

### How depreciation and the analysis horizon interact

Depreciation is always spread over the asset's own useful life, never over the
analysis horizon you happen to select - the depreciation schedule is a property
of the asset, not of how many years you choose to look at. The asset only earns
its revenue uplift, cost savings, and maintenance cost while it is in service:
for `min(useful_life_years, horizon_years)` years.

- If useful life ends **before or at** the end of the horizon, the asset is
  fully depreciated down to its residual value by the time it is retired, and
  no further benefit (or cost) is assumed afterward - no free reinvestment.
- If the horizon ends **before** the asset's useful life is over, the residual
  value is treated as your best estimate of what you'd recover if you exited
  at that point; the model does not separately calculate a taxable gain or
  loss against the asset's remaining book value in that case, so treat it as
  an approximation for early-exit scenarios rather than a precise disposal-tax
  calculation.

### On NPV vs. IRR vs. Profitability Index

The recommendation is based on NPV (total value created), which is the right
primary criterion when comparing mutually exclusive projects with no capital
constraint. NPV alone, though, favors the biggest investment, not the most
capital-efficient one - check IRR (the break-even discount rate) and the
Profitability Index (present value of future cash flows per dollar invested)
when comparing assets that require very different amounts of capital.

## Run locally

```bash
cd "/Users/angeles/Documents/Codex/2026-08-25/referenced-chatgpt-conversation-this-is-an/outputs/instanter_assets_tool"
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
streamlit run app.py --server.port 8503
```

Open:

```text
http://localhost:8503
```

## Neon/Postgres

Create `.streamlit/secrets.toml`:

```toml
[connections.neon]
url = "YOUR_NEON_POSTGRES_URL"
```

The app stores generated scenarios in a separate table:

```text
asset_scenarios
```
