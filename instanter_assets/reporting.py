from __future__ import annotations

from io import BytesIO
from typing import Any

import pandas as pd
from reportlab.lib import colors
from reportlab.lib.enums import TA_LEFT
from reportlab.lib.pagesizes import letter
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import inch
from reportlab.platypus import KeepTogether, Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle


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


def build_asset_report_pdf(
    scenario_name: str,
    assumptions: dict[str, Any],
    insights: list[dict[str, str]],
    comparison: pd.DataFrame,
    yearly_plot: pd.DataFrame,
) -> bytes:
    buffer = BytesIO()
    doc = SimpleDocTemplate(
        buffer,
        pagesize=letter,
        rightMargin=0.55 * inch,
        leftMargin=0.55 * inch,
        topMargin=0.55 * inch,
        bottomMargin=0.55 * inch,
    )
    styles = _styles()
    story: list[Any] = []

    story.append(Paragraph("INSTANTER ASSETS", styles["brand"]))
    story.append(Paragraph("The Fixed Asset Investment Decision Tool", styles["title"]))
    story.append(Paragraph(scenario_name, styles["scenario"]))
    story.append(Paragraph("A decision simulator for comparing fixed asset acquisition alternatives over time.", styles["body"]))
    story.append(Spacer(1, 0.20 * inch))

    story.append(Paragraph("Actual Assumptions", styles["section"]))
    story.append(_actual_assumptions_table(assumptions))
    story.append(Spacer(1, 0.15 * inch))

    story.append(Paragraph("Asset Inputs", styles["section"]))
    story.extend(_asset_input_cards(assumptions, styles))
    story.append(Spacer(1, 0.20 * inch))

    story.append(Paragraph("Summary Findings & Insights", styles["section"]))
    story.append(_insight_table(insights, styles))
    story.append(Spacer(1, 0.20 * inch))

    story.append(Paragraph("Comparative KPIs", styles["section"]))
    story.append(_comparison_table(comparison))
    story.append(Spacer(1, 0.20 * inch))

    story.append(Paragraph("Cash Flow Evolution", styles["section"]))
    story.extend(_cash_flow_tables_by_asset(yearly_plot, styles))

    doc.build(story)
    return buffer.getvalue()


def _styles() -> dict[str, ParagraphStyle]:
    base = getSampleStyleSheet()
    return {
        "brand": ParagraphStyle(
            "brand",
            parent=base["Normal"],
            fontName="Helvetica-Bold",
            fontSize=14,
            textColor=colors.HexColor("#0f766e"),
            spaceAfter=8,
        ),
        "title": ParagraphStyle(
            "title",
            parent=base["Title"],
            fontName="Helvetica-Bold",
            fontSize=23,
            leading=28,
            textColor=colors.HexColor("#17202a"),
            alignment=TA_LEFT,
            spaceAfter=6,
        ),
        "scenario": ParagraphStyle(
            "scenario",
            parent=base["Heading2"],
            fontName="Helvetica-Bold",
            fontSize=15,
            textColor=colors.HexColor("#17202a"),
            spaceAfter=8,
        ),
        "section": ParagraphStyle(
            "section",
            parent=base["Heading2"],
            fontName="Helvetica-Bold",
            fontSize=16,
            textColor=colors.HexColor("#17202a"),
            spaceBefore=8,
            spaceAfter=8,
        ),
        "card_title": ParagraphStyle("card_title", parent=base["Normal"], fontName="Helvetica-Bold", fontSize=10.5),
        "body": ParagraphStyle(
            "body",
            parent=base["BodyText"],
            fontName="Helvetica",
            fontSize=9.2,
            leading=12.5,
            textColor=colors.HexColor("#5f6f7a"),
        ),
    }


def _actual_assumptions_table(assumptions: dict[str, Any]) -> Table:
    rows = [
        ["Variable", "Value"],
        ["Time Horizon (Years)", f"{assumptions.get('horizon_years', 'n/a')} years"],
        ["Discount rate", f"{float(assumptions.get('discount_rate_pct', 0)):.1f}%"],
        ["Tax rate", f"{float(assumptions.get('tax_rate_pct', 0)):.1f}%"],
    ]
    table = Table(rows, colWidths=[2.6 * inch, 3.2 * inch])
    table.setStyle(_table_style())
    return table


def _asset_input_cards(assumptions: dict[str, Any], styles: dict[str, ParagraphStyle]) -> list[Any]:
    cards: list[Any] = []
    assets = assumptions.get("assets", {})
    if isinstance(assets, dict):
        for key, values in assets.items():
            if not isinstance(values, dict):
                continue
            rows = [
                [Paragraph(f"{key}: {values.get('display_name') or '-'}", styles["card_title"]), ""],
                ["Purchase price", usd(float(values.get("purchase_price", 0)))],
                ["Implementation cost", usd(float(values.get("implementation_cost", 0)))],
                ["Useful life", f"{int(values.get('useful_life_years', 0))} years"],
                ["Annual revenue uplift", usd(float(values.get("annual_revenue_uplift", 0)))],
                ["Annual cost savings", usd(float(values.get("annual_cost_savings", 0)))],
                ["Annual maintenance cost", usd(float(values.get("annual_maintenance_cost", 0)))],
                ["Residual value", usd(float(values.get("residual_value", 0)))],
            ]
            table = Table(rows, colWidths=[2.25 * inch, 3.95 * inch])
            table.setStyle(_card_table_style())
            cards.extend([table, Spacer(1, 0.10 * inch)])
    return cards


def _insight_table(insights: list[dict[str, str]], styles: dict[str, ParagraphStyle]) -> Table:
    cells = []
    for item in insights:
        is_warning = bool(item.get("warning"))
        metric_color = "#b45309" if is_warning else "#0f766e"
        title_text = item["title"] + (" (Does not meet required return)" if is_warning else "")
        body_html = f'<font color="#b45309"><b>{item["body"]}</b></font>' if is_warning else item["body"]
        cells.append(
            [
                Paragraph(title_text, styles["card_title"]),
                Paragraph(f'<font color="{metric_color}"><b>{item["metric"]}</b></font>', styles["body"]),
                Paragraph(body_html, styles["body"]),
            ]
        )
    table = Table([cells], colWidths=[2.35 * inch, 2.35 * inch, 2.35 * inch])
    table.setStyle(_card_table_style())
    return table


def _comparison_table(comparison: pd.DataFrame) -> Table:
    rows = [["Asset", "Initial Investment", "NPV", "Net Value", "ROI", "IRR", "PI", "Payback"]]
    for _, row in comparison.iterrows():
        rows.append(
            [
                row["asset"],
                usd(float(row["initial_investment"])),
                usd(float(row["npv"])),
                usd(float(row["net_value"])),
                pct(row["roi"]),
                pct(row["irr"]),
                pi_label(row["profitability_index"]),
                payback_label(row["payback_year"]),
            ]
        )
    table = Table(
        rows,
        colWidths=[1.55 * inch, 0.95 * inch, 0.8 * inch, 0.8 * inch, 0.65 * inch, 0.65 * inch, 0.55 * inch, 0.75 * inch],
    )
    table.setStyle(_table_style(font_size=7.2))
    return table


def _yearly_table(yearly_plot: pd.DataFrame) -> Table:
    rows = [["Year", "Asset", "Free Cash Flow", "Cumulative Cash Flow", "Discounted Cash Flow"]]
    for _, row in yearly_plot.iterrows():
        rows.append(
            [
                f"Year {int(row['year'])}",
                row["asset_short"],
                usd(float(row["free_cash_flow"])),
                usd(float(row["cumulative_cash_flow"])),
                usd(float(row["discounted_cash_flow"])),
            ]
        )
    table = Table(rows, colWidths=[0.75 * inch, 1.45 * inch, 1.25 * inch, 1.35 * inch, 1.35 * inch])
    table.setStyle(_table_style(font_size=7.5))
    return table


def _cash_flow_tables_by_asset(yearly_plot: pd.DataFrame, styles: dict[str, ParagraphStyle]) -> list[Any]:
    sections: list[Any] = []
    if yearly_plot.empty:
        return sections

    sort_columns = ["asset_short", "year"] if "asset_short" in yearly_plot.columns else ["asset", "year"]
    ordered = yearly_plot.sort_values(sort_columns)

    for _, asset_df in ordered.groupby("asset", sort=False):
        asset_name = str(asset_df["asset"].iloc[0])
        rows = [["Year", "Free Cash Flow", "Cumulative Cash Flow", "Discounted Cash Flow"]]
        for _, row in asset_df.iterrows():
            rows.append(
                [
                    f"Year {int(row['year'])}",
                    usd(float(row["free_cash_flow"])),
                    usd(float(row["cumulative_cash_flow"])),
                    usd(float(row["discounted_cash_flow"])),
                ]
            )

        table = Table(rows, colWidths=[0.9 * inch, 1.55 * inch, 1.75 * inch, 1.75 * inch])
        table.setStyle(_table_style(font_size=8.0))
        sections.extend(
            [
                KeepTogether(
                    [
                        Paragraph(asset_name, styles["card_title"]),
                        Spacer(1, 0.06 * inch),
                        table,
                    ]
                ),
                Spacer(1, 0.14 * inch),
            ]
        )

    return sections


def _table_style(font_size: float = 8.2) -> TableStyle:
    return TableStyle(
        [
            ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#f3f6f8")),
            ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
            ("FONTSIZE", (0, 0), (-1, -1), font_size),
            ("GRID", (0, 0), (-1, -1), 0.5, colors.HexColor("#d8e1e7")),
            ("VALIGN", (0, 0), (-1, -1), "TOP"),
            ("LEFTPADDING", (0, 0), (-1, -1), 5),
            ("RIGHTPADDING", (0, 0), (-1, -1), 5),
            ("TOPPADDING", (0, 0), (-1, -1), 6),
            ("BOTTOMPADDING", (0, 0), (-1, -1), 6),
        ]
    )


def _card_table_style() -> TableStyle:
    style = _table_style(font_size=8.4)
    style.add("SPAN", (0, 0), (-1, 0))
    style.add("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#eef8f7"))
    style.add("FONTNAME", (0, 1), (0, -1), "Helvetica-Bold")
    return style
