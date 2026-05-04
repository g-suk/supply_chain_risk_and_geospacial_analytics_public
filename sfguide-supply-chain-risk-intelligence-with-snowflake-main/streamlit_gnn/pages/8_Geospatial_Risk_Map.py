"""
Geospatial Risk Map Page

Interactive pydeck map showing vendor locations, regional risk zones,
and trade route arcs with disruption scenario simulation.
"""

import streamlit as st
import pandas as pd
import pydeck as pdk
import json
import os
import sys
from pathlib import Path
from snowflake.snowpark.context import get_active_session

sys.path.insert(0, str(Path(__file__).parent.parent))
from utils.data_loader import run_queries_parallel, DB_SCHEMA
from utils.sidebar import render_sidebar, render_star_callout

GEOJSON_PATH = os.path.join(os.path.dirname(os.path.dirname(__file__)), "assets", "countries_simple.geojson")


RISK_COLORS = {
    "CRITICAL": [220,  38,  38, 220],
    "HIGH":     [234,  88,  12, 200],
    "MEDIUM":   [245, 158,  11, 180],
    "LOW":      [ 16, 185, 129, 180],
    None:       [148, 163, 184, 120],
}

RISK_COLORS_HEX = {
    "CRITICAL": "#dc2626",
    "HIGH":     "#ea580c",
    "MEDIUM":   "#f59e0b",
    "LOW":      "#10b981",
}


@st.cache_data(ttl=300)
def load_map_data(_session):
    queries = {
        "vendors": f"SELECT VENDOR_ID, VENDOR_NAME, COUNTRY_CODE, CITY, TIER, FINANCIAL_HEALTH_SCORE, RISK_SCORE, RISK_CATEGORY, CONFIDENCE, LATITUDE, LONGITUDE FROM {DB_SCHEMA}.VW_VENDOR_RISK_GEOSPATIAL",
        "regions": f"SELECT REGION_CODE, REGION_NAME, BASE_RISK_SCORE, GEOPOLITICAL_RISK, NATURAL_DISASTER_RISK, INFRASTRUCTURE_SCORE, VENDOR_COUNT, AVG_VENDOR_RISK, HIGH_RISK_VENDOR_COUNT, LATITUDE, LONGITUDE FROM {DB_SCHEMA}.VW_REGION_RISK_GEOSPATIAL",
        "trades":  f"SELECT BOL_ID, SHIPPER_NAME, SHIPPER_COUNTRY, CONSIGNEE_NAME, CONSIGNEE_COUNTRY, HS_DESCRIPTION, VALUE_USD, WEIGHT_KG, SHIP_DATE, PORT_OF_ORIGIN, PORT_OF_DESTINATION, ORIGIN_LAT, ORIGIN_LON, DEST_LAT, DEST_LON, DISTANCE_KM FROM {DB_SCHEMA}.VW_TRADE_ROUTES_GEOSPATIAL",
    }
    return run_queries_parallel(_session, queries, max_workers=3)


@st.cache_data(ttl=300)
def load_disruption_data(_session, region_code: str):
    query = f"""
        SELECT DISTINCT v.VENDOR_ID
        FROM {DB_SCHEMA}.VENDORS v
        WHERE v.COUNTRY_CODE = '{region_code}'
        UNION
        SELECT DISTINCT f.value::STRING AS VENDOR_ID
        FROM {DB_SCHEMA}.BOTTLENECKS_GNN b,
             LATERAL FLATTEN(input => b.DEPENDENT_NODES) f
        WHERE b.NODE_ID IN (
            SELECT VENDOR_ID FROM {DB_SCHEMA}.VENDORS
            WHERE COUNTRY_CODE = '{region_code}'
        )
    """
    try:
        result = _session.sql(query).to_pandas()
        return set(result["VENDOR_ID"].tolist())
    except Exception:
        return set()


def export_to_geojson(df, lon_col, lat_col, properties):
    features = []
    for _, row in df.iterrows():
        if pd.notna(row.get(lon_col)) and pd.notna(row.get(lat_col)):
            feature = {
                "type": "Feature",
                "geometry": {
                    "type": "Point",
                    "coordinates": [float(row[lon_col]), float(row[lat_col])]
                },
                "properties": {
                    prop: (row[prop].item() if hasattr(row[prop], 'item') else row[prop])
                    for prop in properties if prop in row.index
                }
            }
            features.append(feature)
    return {"type": "FeatureCollection", "features": features}


def assign_vendor_colors(df, disrupted_vendors):
    df = df.copy()
    def get_rgba(row):
        if disrupted_vendors and row["VENDOR_ID"] in disrupted_vendors:
            return pd.Series({"R": 255, "G": 0, "B": 255, "A": 255})
        c = RISK_COLORS.get(row.get("RISK_CATEGORY"), RISK_COLORS[None])
        return pd.Series({"R": c[0], "G": c[1], "B": c[2], "A": c[3]})
    df[["R", "G", "B", "A"]] = df.apply(get_rgba, axis=1)
    df["R"] = df["R"].astype(int)
    df["G"] = df["G"].astype(int)
    df["B"] = df["B"].astype(int)
    df["A"] = df["A"].astype(int)
    def get_radius(row):
        base = 50000
        score = row.get("RISK_SCORE")
        if score is not None and pd.notna(score):
            return base + float(score) * 100000
        return base
    df["RADIUS"] = df.apply(get_radius, axis=1)
    return df


def sanitize_for_pydeck(df, columns):
    cols = [c for c in columns if c in df.columns]
    out = df[cols].copy()
    for c in out.columns:
        if out[c].dtype.kind == 'f':
            out[c] = out[c].astype(float)
        elif out[c].dtype.kind == 'i':
            out[c] = out[c].astype(int)
        elif out[c].dtype.kind == 'O':
            out[c] = out[c].astype(str)
    return out


def build_vendor_layer(df):
    cols = ["LONGITUDE", "LATITUDE", "RADIUS", "R", "G", "B", "A",
            "VENDOR_NAME", "RISK_CATEGORY", "RISK_SCORE", "CITY", "COUNTRY_CODE", "TIER", "VENDOR_ID"]
    safe = sanitize_for_pydeck(df, cols)
    safe["TT_TITLE"] = safe["VENDOR_NAME"].astype(str)
    safe["TT_LINE1"] = "Risk: " + safe["RISK_CATEGORY"].astype(str) + " (" + safe["RISK_SCORE"].astype(str) + ")"
    safe["TT_LINE2"] = "Location: " + safe["CITY"].astype(str) + ", " + safe["COUNTRY_CODE"].astype(str)
    safe["TT_LINE3"] = "Tier: " + safe["TIER"].astype(str)
    return pdk.Layer(
        "ScatterplotLayer",
        data=safe,
        get_position=["LONGITUDE", "LATITUDE"],
        get_radius="RADIUS",
        get_fill_color=["R", "G", "B", "A"],
        pickable=True,
        auto_highlight=True,
        opacity=0.8,
    )


def build_region_layer(region_risk_df):
    region_data = []
    for _, row in region_risk_df.iterrows():
        if pd.notna(row.get("LATITUDE")) and pd.notna(row.get("LONGITUDE")):
            risk = float(row.get("BASE_RISK_SCORE", 0.3))
            r = int(min(255, risk * 400))
            g = int(max(0, 200 - risk * 300))
            region_data.append({
                "LATITUDE": float(row["LATITUDE"]),
                "LONGITUDE": float(row["LONGITUDE"]),
                "REGION_NAME": str(row["REGION_NAME"]),
                "BASE_RISK_SCORE": risk,
                "VENDOR_COUNT": int(row.get("VENDOR_COUNT", 0)),
                "R": r, "G": g, "B": 50, "A": 160,
                "RADIUS": 300000 + int(risk * 500000),
            })
    if not region_data:
        return None
    safe = sanitize_for_pydeck(
        pd.DataFrame(region_data),
        ["LONGITUDE", "LATITUDE", "RADIUS", "R", "G", "B", "A", "REGION_NAME", "BASE_RISK_SCORE", "VENDOR_COUNT"]
    )
    safe["TT_TITLE"] = safe["REGION_NAME"].astype(str) + " Region"
    safe["TT_LINE1"] = "Base Risk Score: " + safe["BASE_RISK_SCORE"].astype(str)
    safe["TT_LINE2"] = "Vendors in Region: " + safe["VENDOR_COUNT"].astype(str)
    safe["TT_LINE3"] = ""
    return pdk.Layer(
        "ScatterplotLayer",
        data=safe,
        get_position=["LONGITUDE", "LATITUDE"],
        get_radius="RADIUS",
        get_fill_color=["R", "G", "B", "A"],
        pickable=True,
        opacity=0.3,
        stroked=True,
        get_line_color=[100, 100, 100, 150],
        line_width_min_pixels=1,
    )


def build_arc_layer(df):
    cols = ["ORIGIN_LON", "ORIGIN_LAT", "DEST_LON", "DEST_LAT",
            "HS_DESCRIPTION", "VALUE_USD", "SHIP_DATE",
            "SHIPPER_NAME", "CONSIGNEE_NAME", "PORT_OF_ORIGIN", "PORT_OF_DESTINATION"]
    safe = sanitize_for_pydeck(df, cols)
    safe["TT_TITLE"] = safe["SHIPPER_NAME"].astype(str) + " -> " + safe["CONSIGNEE_NAME"].astype(str)
    safe["TT_LINE1"] = safe["HS_DESCRIPTION"].astype(str)
    safe["TT_LINE2"] = safe["PORT_OF_ORIGIN"].astype(str) + " -> " + safe["PORT_OF_DESTINATION"].astype(str)
    safe["TT_LINE3"] = "Value: $" + safe["VALUE_USD"].astype(str)
    return pdk.Layer(
        "ArcLayer",
        data=safe,
        get_source_position=["ORIGIN_LON", "ORIGIN_LAT"],
        get_target_position=["DEST_LON", "DEST_LAT"],
        get_source_color=[41, 181, 232, 180],
        get_target_color=[99, 102, 241, 180],
        get_width=2,
        pickable=True,
        auto_highlight=True,
    )


@st.cache_data(ttl=600)
def load_geojson():
    try:
        with open(GEOJSON_PATH, "r") as f:
            return json.load(f)
    except Exception:
        return None


def build_choropleth_layer(vendors_df, regions_df):
    geojson = load_geojson()
    if not geojson:
        return None

    region_risk = {}
    if not regions_df.empty:
        for _, row in regions_df.iterrows():
            region_risk[row["REGION_CODE"]] = float(row.get("BASE_RISK_SCORE", 0.3))

    vendor_stats = vendors_df.groupby("COUNTRY_CODE").agg(
        VENDOR_COUNT=("VENDOR_ID", "count"),
        AVG_GNN_RISK=("RISK_SCORE", "mean"),
        MAX_GNN_RISK=("RISK_SCORE", "max"),
    ).reset_index()
    stats_map = {}
    for _, row in vendor_stats.iterrows():
        stats_map[row["COUNTRY_CODE"]] = {
            "vendor_count": int(row["VENDOR_COUNT"]),
            "avg_gnn_risk": float(row["AVG_GNN_RISK"]),
            "max_gnn_risk": float(row["MAX_GNN_RISK"]),
        }

    features = []
    for feat in geojson.get("features", []):
        iso = feat.get("properties", {}).get("ISO_A3", "")
        stats = stats_map.get(iso)
        if not stats:
            continue
        base_risk = region_risk.get(iso, 0.3)
        blended_risk = max(base_risk, stats["avg_gnn_risk"])
        r = int(min(255, blended_risk * 450))
        g = int(max(0, 220 - blended_risk * 400))
        opacity = min(200, 60 + stats["vendor_count"] * 15)
        country_name = feat["properties"].get("NAME", iso)
        slim_props = {
            "ISO_A3": iso,
            "NAME": country_name,
            "BASE_RISK": round(base_risk, 2),
            "VENDOR_COUNT": stats["vendor_count"],
            "AVG_GNN_RISK": round(stats["avg_gnn_risk"], 3),
            "MAX_GNN_RISK": round(stats["max_gnn_risk"], 3),
            "fill_color": [r, g, 30, opacity],
            "TT_TITLE": country_name,
            "TT_LINE1": "Region Risk: " + str(round(base_risk, 2)) + " | GNN Avg: " + str(round(stats["avg_gnn_risk"], 3)),
            "TT_LINE2": "Vendors: " + str(stats["vendor_count"]) + " | Max GNN Risk: " + str(round(stats["max_gnn_risk"], 3)),
            "TT_LINE3": "Blended Risk: " + str(round(blended_risk, 3)),
        }
        features.append({
            "type": "Feature",
            "geometry": feat["geometry"],
            "properties": slim_props,
        })

    if not features:
        return None

    return pdk.Layer(
        "GeoJsonLayer",
        data={"type": "FeatureCollection", "features": features},
        get_fill_color="properties.fill_color",
        get_line_color=[100, 100, 100, 80],
        line_width_min_pixels=1,
        pickable=True,
        auto_highlight=True,
        opacity=0.5,
    )


def render_legend():
    st.markdown("#### Risk Legend")
    for category, hex_color in RISK_COLORS_HEX.items():
        st.markdown(f"""
        <div class="legend-item">
            <div class="legend-dot" style="background: {hex_color};"></div>
            {category}
        </div>
        """, unsafe_allow_html=True)
    st.markdown("""
    <div class="legend-item">
        <div class="legend-dot" style="background: #ff00ff;"></div>
        Disrupted (scenario)
    </div>
    """, unsafe_allow_html=True)


def main():
    st.set_page_config(
        page_title="Geospatial Risk Map",
        page_icon=None,
        layout="wide",
        initial_sidebar_state="expanded"
    )

    st.markdown("""
<style>
    .stApp {
        background: linear-gradient(180deg, #001a33 0%, #002952 100%);
    }
    .page-header {
        font-size: 2.5rem;
        font-weight: 800;
        color: #f8fafc;
        margin-bottom: 0.5rem;
    }
    .page-subheader {
        font-size: 1.2rem;
        color: #94a3b8;
        margin-bottom: 2rem;
    }
    .section-header {
        font-size: 1.5rem;
        font-weight: 700;
        color: #f8fafc;
        margin: 2rem 0 1rem 0;
        padding-bottom: 0.5rem;
        border-bottom: 2px solid #003d7a;
    }
    .legend-item {
        display: flex;
        align-items: center;
        gap: 8px;
        margin: 4px 0;
        font-size: 0.85rem;
        color: #e2e8f0;
    }
    .legend-dot {
        width: 14px;
        height: 14px;
        border-radius: 50%;
        flex-shrink: 0;
    }
    #MainMenu {visibility: hidden;}
    footer {visibility: hidden;}
    .stDeployButton {display: none;}
    [data-testid="stSidebarNav"] {display: none;}
    [data-testid="stSidebar"] {
        background: linear-gradient(180deg, #001a33 0%, #002952 100%) !important;
    }
    [data-testid="stSidebar"] [data-testid="stMarkdownContainer"] p,
    [data-testid="stSidebar"] [data-testid="stMarkdownContainer"] h3,
    [data-testid="stSidebar"] [data-testid="stMarkdownContainer"] h4,
    [data-testid="stSidebar"] [data-testid="stCaptionContainer"],
    [data-testid="stSidebar"] .stPageLink a,
    [data-testid="stSidebar"] button {
        color: #e2e8f0 !important;
    }
    h1, h2, h3, h4, h5, h6,
    [data-testid="stMarkdownContainer"] p,
    [data-testid="stMarkdownContainer"] li,
    [data-testid="stMarkdownContainer"] strong,
    [data-testid="stMarkdownContainer"] em,
    [data-testid="stCaptionContainer"],
    [data-testid="stMetricLabel"] label,
    [data-testid="stMetricLabel"],
    [data-testid="stMetricValue"],
    [data-testid="stMetricDelta"],
    .stSelectbox label, .stSlider label, .stRadio label,
    .stNumberInput label, .stTextInput label, .stTextArea label,
    [data-testid="stExpander"] summary,
    [data-testid="stExpander"] summary span,
    .stPageLink a,
    [data-testid="stWidgetLabel"] p,
    hr {
        color: #e2e8f0 !important;
    }
    [data-testid="stMetricDelta"] svg { fill: currentColor !important; }
    hr { border-color: #003d7a !important; }
</style>
""", unsafe_allow_html=True)

    session = get_active_session()

    render_sidebar()

    render_star_callout("geospatial")

    st.markdown("""
    <div class="page-header">Geospatial Risk Map</div>
    <div class="page-subheader">Location-aware supply chain risk visualization with scenario analysis</div>
    """, unsafe_allow_html=True)

    data = load_map_data(session)
    vendors_df = data.get("vendors", pd.DataFrame())
    regions_df = data.get("regions", pd.DataFrame())
    trades_df  = data.get("trades", pd.DataFrame())

    with st.sidebar:
        st.markdown("### Map Filters")

        available_categories = sorted(
            [c for c in vendors_df["RISK_CATEGORY"].dropna().unique()]
        ) if not vendors_df.empty else []
        selected_categories = st.multiselect(
            "Risk Category",
            options=available_categories,
            default=available_categories,
            help="Filter vendors by GNN risk category"
        )

        available_regions = sorted(
            regions_df["REGION_NAME"].dropna().unique().tolist()
        ) if not regions_df.empty else []
        selected_regions = st.multiselect(
            "Region",
            options=available_regions,
            default=available_regions,
            help="Filter by geographic region"
        )

        tier_range = st.slider(
            "Vendor Tier",
            min_value=1,
            max_value=3,
            value=(1, 3),
            help="Filter by supply chain tier"
        )

        show_trade_routes = st.checkbox(
            "Show Trade Routes",
            value=True,
            help="Toggle ArcLayer showing port-to-port trade flows"
        )

        show_choropleth = st.checkbox(
            "Show Country Risk Boundaries",
            value=True,
            help="Fill country polygons by aggregated vendor risk (GeoJSON + ST_WITHIN)"
        )

        st.markdown("---")

        region_name_to_code = dict(zip(regions_df["REGION_NAME"], regions_df["REGION_CODE"])) if not regions_df.empty else {}
        disrupt_region = st.selectbox(
            "Disrupt Region (Scenario)",
            options=["None"] + available_regions,
            index=0,
            help="Simulate a disruption: highlights vendors in the selected region "
                 "and those connected via bottleneck dependencies"
        )

        st.markdown("---")
        render_legend()

    disrupted_vendors = set()
    if disrupt_region != "None":
        region_code = region_name_to_code.get(disrupt_region)
        if region_code:
            disrupted_vendors = load_disruption_data(session, region_code)

    filtered_vendors = vendors_df.copy()
    if not filtered_vendors.empty:
        if selected_categories:
            filtered_vendors = filtered_vendors[
                filtered_vendors["RISK_CATEGORY"].isin(selected_categories)
                | filtered_vendors["VENDOR_ID"].isin(disrupted_vendors)
            ]
        region_codes_selected = [
            code for name, code in region_name_to_code.items()
            if name in selected_regions
        ]
        if region_codes_selected:
            filtered_vendors = filtered_vendors[
                filtered_vendors["COUNTRY_CODE"].isin(region_codes_selected)
                | filtered_vendors["VENDOR_ID"].isin(disrupted_vendors)
            ]
        filtered_vendors = filtered_vendors[
            (filtered_vendors["TIER"] >= tier_range[0])
            & (filtered_vendors["TIER"] <= tier_range[1])
            | filtered_vendors["VENDOR_ID"].isin(disrupted_vendors)
        ]
        filtered_vendors = filtered_vendors.dropna(subset=["LATITUDE", "LONGITUDE"])
        filtered_vendors = assign_vendor_colors(filtered_vendors, disrupted_vendors)

    filtered_trades = trades_df.copy()
    if not filtered_trades.empty:
        filtered_trades = filtered_trades.dropna(
            subset=["ORIGIN_LAT", "ORIGIN_LON", "DEST_LAT", "DEST_LON"]
        )

    m_col1, m_col2, m_col3, m_col4 = st.columns(4)
    with m_col1:
        st.metric("Vendors Shown", len(filtered_vendors))
    with m_col2:
        st.metric("Regions", len(regions_df))
    with m_col3:
        st.metric("Trade Routes", len(filtered_trades) if show_trade_routes else 0)
    with m_col4:
        st.metric("Disrupted Vendors", len(disrupted_vendors) if disrupt_region != "None" else "N/A")

    layers = []
    region_layer = build_region_layer(regions_df)
    if region_layer:
        layers.append(region_layer)

    if not filtered_vendors.empty:
        layers.append(build_vendor_layer(filtered_vendors))

    if show_trade_routes and not filtered_trades.empty:
        layers.append(build_arc_layer(filtered_trades))

    if show_choropleth and not vendors_df.empty:
        choropleth_layer = build_choropleth_layer(vendors_df, regions_df)
        if choropleth_layer:
            layers.insert(0, choropleth_layer)

    view_state = pdk.ViewState(
        latitude=20,
        longitude=30,
        zoom=1.8,
        pitch=25,
    )

    tooltip = {
        "html": "<b>{TT_TITLE}</b><br/>{TT_LINE1}<br/>{TT_LINE2}<br/>{TT_LINE3}",
        "style": {"color": "white", "backgroundColor": "#002952", "fontSize": "13px", "padding": "8px 12px"}
    }

    st.pydeck_chart(
        pdk.Deck(
            layers=layers,
            initial_view_state=view_state,
            tooltip=tooltip,
        ),
        use_container_width=True,
    )

    st.divider()
    with st.expander("Vendor Details", expanded=False):
        if not filtered_vendors.empty:
            display_cols = [
                "VENDOR_ID", "VENDOR_NAME", "COUNTRY_CODE", "CITY",
                "TIER", "RISK_SCORE", "RISK_CATEGORY", "FINANCIAL_HEALTH_SCORE",
                "LATITUDE", "LONGITUDE"
            ]
            display_df = filtered_vendors[[c for c in display_cols if c in filtered_vendors.columns]]
            st.dataframe(display_df, use_container_width=True, hide_index=True)
        else:
            st.info("No vendors match the current filters.")

    with st.expander("Export for Kepler.gl", expanded=False):
        st.markdown("Download vendor risk data as GeoJSON for use in [kepler.gl](https://kepler.gl/) or other geospatial tools.")
        if not filtered_vendors.empty:
            geojson_export = export_to_geojson(
                filtered_vendors, "LONGITUDE", "LATITUDE",
                ["VENDOR_ID", "VENDOR_NAME", "COUNTRY_CODE", "CITY",
                 "TIER", "RISK_SCORE", "RISK_CATEGORY"]
            )
            st.download_button(
                "Download GeoJSON",
                data=json.dumps(geojson_export, indent=2),
                file_name="vendor_risk_geospatial.geojson",
                mime="application/geo+json"
            )

    with st.expander("Trade Route Distances", expanded=False):
        try:
            distances_df = session.sql(f"SELECT ORIGIN_PORT, DESTINATION_PORT, ORIGIN_COUNTRY, DEST_COUNTRY, DISTANCE_KM, ESTIMATED_TRAVEL_TIME_HOURS, MODE FROM {DB_SCHEMA}.TRADE_ROUTE_DISTANCES ORDER BY DISTANCE_KM DESC").to_pandas()
            st.dataframe(distances_df, use_container_width=True, hide_index=True)
        except Exception:
            st.info("Trade route distances not available.")

    

if __name__ == "__main__":
    main()
