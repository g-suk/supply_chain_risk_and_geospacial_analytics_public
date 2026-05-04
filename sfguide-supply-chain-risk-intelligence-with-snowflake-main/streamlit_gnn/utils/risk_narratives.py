"""
Risk Narratives - Contextual explanations for regional supply chain risks.

This module provides human-readable risk factor explanations that transform
abstract risk scores into actionable intelligence for the Streamlit UI.

Key regions with critical risk profiles:
- China (CHN): Chromoly steel supply concentration + geopolitical/export risks
- DR Congo (COD): Rare earth magnet supply concentration + ESG/conflict risks
"""

REGION_RISK_NARRATIVES = {
    "CHN": {
        "flag": "\U0001f1e8\U0001f1f3",
        "name": "China",
        "headline": "Critical Risk: Chromoly Steel Supply Concentration",
        "summary": (
            "China's elevated risk combines geopolitical tensions, export controls, "
            "and single-source concentration for critical chromoly steel tubing used in chassis and roll cage manufacturing."
        ),
        "factors": [
            {
                "icon": "\U0001f4dc",
                "name": "Export Controls",
                "risk": "HIGH",
                "desc": "Steel and critical materials export restrictions amid trade tensions",
            },
            {
                "icon": "\u2694\ufe0f",
                "name": "Geopolitical Risk",
                "risk": "HIGH",
                "desc": "US-China trade war, tariffs, and sanctions affecting steel imports",
            },
            {
                "icon": "\U0001f3ed",
                "name": "Single-Source Dependency",
                "risk": "CRITICAL",
                "desc": "70%+ of chassis manufacturers depend on one Chinese chromoly supplier",
            },
            {
                "icon": "\U0001f6a2",
                "name": "Shipping Disruption",
                "risk": "MEDIUM",
                "desc": "Pacific shipping delays, port congestion, container shortages",
            },
            {
                "icon": "\U0001f4c9",
                "name": "Quality Variance",
                "risk": "MEDIUM",
                "desc": "Inconsistent steel grade quality from secondary Chinese mills",
            },
        ],
        "bottleneck_connection": "Jiaxing Chromoly Tube Works",
        "bottleneck_impact": "Supplies 70%+ of chassis and roll cage manufacturers",
        "commodity": "Chromoly Steel",
    },
    "COD": {
        "flag": "\U0001f1e8\U0001f1e9",
        "name": "DR Congo",
        "headline": "Critical Risk: Rare Earth Magnet Supply & ESG Exposure",
        "summary": (
            "DR Congo supplies critical rare earth minerals used in permanent magnets for "
            "electric motors and sensors, with severe geopolitical, ESG, and infrastructure risks."
        ),
        "factors": [
            {
                "icon": "\u2694\ufe0f",
                "name": "Armed Conflict",
                "risk": "CRITICAL",
                "desc": "M23 rebels control mining regions in eastern DRC",
            },
            {
                "icon": "\U0001f477",
                "name": "ESG/Child Labor",
                "risk": "CRITICAL",
                "desc": "Artisanal mining practices raise compliance and reputational risk",
            },
            {
                "icon": "\U0001f3db\ufe0f",
                "name": "Political Instability",
                "risk": "HIGH",
                "desc": "Weak governance, corruption, regulatory uncertainty",
            },
            {
                "icon": "\U0001f6e4\ufe0f",
                "name": "Infrastructure",
                "risk": "HIGH",
                "desc": "Poor roads, limited power grid, logistics bottlenecks",
            },
            {
                "icon": "\U0001f4ca",
                "name": "Global Dependency",
                "risk": "HIGH",
                "desc": "DRC holds critical rare earth reserves with limited alternatives",
            },
        ],
        "bottleneck_connection": "Katanga Rare Earth Mining",
        "bottleneck_impact": "35% concentration for rare earth magnet supply",
        "commodity": "Rare Earth Magnets",
    },
}

BOTTLENECK_TO_REGION = {
    "Jiaxing Chromoly Tube Works": "CHN",
    "Katanga Rare Earth Mining": "COD",
}


RISK_LEVEL_COLORS = {
    "CRITICAL": {"bg": "rgba(220, 38, 38, 0.2)", "border": "#dc2626", "text": "#fca5a5"},
    "HIGH": {"bg": "rgba(234, 88, 12, 0.2)", "border": "#ea580c", "text": "#fdba74"},
    "MEDIUM": {"bg": "rgba(202, 138, 4, 0.2)", "border": "#ca8a04", "text": "#fde047"},
    "LOW": {"bg": "rgba(22, 163, 74, 0.2)", "border": "#16a34a", "text": "#86efac"},
}


def get_region_narrative(region_code: str) -> dict | None:
    return REGION_RISK_NARRATIVES.get(region_code)


def get_region_for_bottleneck(bottleneck_name: str) -> str | None:
    return BOTTLENECK_TO_REGION.get(bottleneck_name)


def has_critical_narrative(region_code: str) -> bool:
    return region_code in REGION_RISK_NARRATIVES


def render_risk_badge_html(risk_level: str) -> str:
    colors = RISK_LEVEL_COLORS.get(risk_level, RISK_LEVEL_COLORS["MEDIUM"])
    return f'<span style="background: {colors["bg"]}; border: 1px solid {colors["border"]}; color: {colors["text"]}; padding: 2px 8px; border-radius: 12px; font-size: 0.75rem; font-weight: 600;">{risk_level}</span>'


def render_risk_factor_html(factor: dict) -> str:
    badge = render_risk_badge_html(factor["risk"])
    return (
        f'<div style="display: flex; justify-content: space-between; align-items: flex-start; padding: 0.75rem 0; border-bottom: 1px solid rgba(51, 65, 85, 0.5);">'
        f'<div style="flex: 1;">'
        f'<div style="color: #f8fafc; font-weight: 600; font-size: 0.9rem;">{factor["icon"]} {factor["name"]}</div>'
        f'<div style="color: #94a3b8; font-size: 0.85rem; margin-top: 0.25rem;">{factor["desc"]}</div>'
        f'</div>'
        f'<div style="margin-left: 1rem;">{badge}</div>'
        f'</div>'
    )


def render_risk_intelligence_card(region_code: str, show_bottleneck: bool = True) -> str:
    narrative = get_region_narrative(region_code)
    if not narrative:
        return ""

    factors_html = "".join(render_risk_factor_html(f) for f in narrative["factors"])

    bottleneck_html = ""
    if show_bottleneck and narrative.get("bottleneck_connection"):
        bottleneck_html = (
            f'<div style="background: rgba(59, 130, 246, 0.1); border: 1px solid #3b82f6; border-radius: 8px; padding: 0.75rem 1rem; margin-top: 1rem;">'
            f'<div style="color: #60a5fa; font-size: 0.8rem; text-transform: uppercase; letter-spacing: 0.05em;">\U0001f4ca Connected Bottleneck</div>'
            f'<div style="color: #f8fafc; font-weight: 600; margin-top: 0.25rem;">{narrative["bottleneck_connection"]}</div>'
            f'<div style="color: #94a3b8; font-size: 0.85rem;">{narrative.get("bottleneck_impact", "")}</div>'
            f'</div>'
        )

    has_critical = any(f["risk"] == "CRITICAL" for f in narrative["factors"])
    header_color = "#dc2626" if has_critical else "#ea580c"

    return (
        f'<div style="background: linear-gradient(135deg, rgba(30, 41, 59, 0.9) 0%, rgba(15, 23, 42, 0.9) 100%); border: 1px solid {header_color}; border-radius: 12px; overflow: hidden; margin: 1rem 0;">'
        f'<div style="background: linear-gradient(135deg, {header_color}22 0%, {header_color}11 100%); border-bottom: 1px solid {header_color}; padding: 1rem 1.25rem;">'
        f'<div style="color: #94a3b8; font-size: 0.85rem; margin-bottom: 0.25rem;">{narrative["flag"]} {narrative["name"].upper()} RISK PROFILE</div>'
        f'<div style="color: {header_color}; font-size: 1.1rem; font-weight: 700;">\u26a0\ufe0f {narrative["headline"]}</div>'
        f'</div>'
        f'<div style="padding: 0.5rem 1.25rem;">'
        f'<div style="color: #cbd5e1; font-size: 0.9rem; line-height: 1.5; padding: 0.75rem 0; border-bottom: 1px solid rgba(51, 65, 85, 0.5);">{narrative["summary"]}</div>'
        f'{factors_html}'
        f'{bottleneck_html}'
        f'</div>'
        f'</div>'
    )


def render_compact_risk_card(region_code: str) -> str:
    narrative = get_region_narrative(region_code)
    if not narrative:
        return ""

    critical_count = sum(1 for f in narrative["factors"] if f["risk"] == "CRITICAL")
    high_count = sum(1 for f in narrative["factors"] if f["risk"] == "HIGH")

    risk_summary = []
    if critical_count:
        risk_summary.append(f"{critical_count} CRITICAL")
    if high_count:
        risk_summary.append(f"{high_count} HIGH")

    risk_text = " \u00b7 ".join(risk_summary) if risk_summary else "Elevated Risk"

    has_critical = critical_count > 0
    border_color = "#dc2626" if has_critical else "#ea580c"

    return (
        f'<div style="background: rgba(30, 41, 59, 0.8); border-left: 3px solid {border_color}; border-radius: 0 8px 8px 0; padding: 0.75rem 1rem; margin: 0.5rem 0;">'
        f'<div style="display: flex; justify-content: space-between; align-items: center;">'
        f'<div>'
        f'<span style="color: #f8fafc; font-weight: 600;">{narrative["flag"]} {narrative["name"]}</span>'
        f'<span style="color: #64748b; margin-left: 0.5rem;">\u2014 {narrative["commodity"]} Supply Risk</span>'
        f'</div>'
        f'<div style="color: {border_color}; font-size: 0.8rem; font-weight: 600;">{risk_text}</div>'
        f'</div>'
        f'<div style="color: #94a3b8; font-size: 0.85rem; margin-top: 0.25rem;">{narrative["headline"]}</div>'
        f'</div>'
    )
