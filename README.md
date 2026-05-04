# Supply Chain Risk Intelligence for Manufacturing: Achieve N-Tier Visibility with Snowflake

Detect unknown supply chain vulnerabilities using Graph Neural Networks (PyTorch Geometric) on Snowflake with GPU-accelerated notebooks, Cortex Agent, geospatial analysis, and a multi-page Streamlit dashboard -- all running natively in Snowflake with no external infrastructure.

## Scenario

An offroad powersports manufacturer sources from 50+ vendors across 9 countries for a high-performance side-by-side UTV. Traditional ERP dashboards show a diversified supply base, but GNN analysis of trade data reveals hidden Tier-2+ concentration risks invisible to conventional analytics.

## What You Will Build

- A GPU-accelerated notebook that trains a GraphSAGE model on supply chain data
- Risk scores propagated through multi-tier supplier networks
- Predicted unknown Tier-2+ dependencies via link prediction
- Identified bottlenecks and single points of failure
- Geospatial risk visualization with country choropleth and trade route mapping
- A Cortex Agent for natural language supply chain queries
- A 10-page Streamlit dashboard for risk visualization and mitigation planning

## What You Will Learn

- How to train Graph Neural Networks using PyTorch Geometric in Snowflake Notebooks
- How to use GPU compute pools for ML workloads
- How to use RAPIDS cuGraph for GPU-accelerated graph analytics
- How to create a Cortex Agent with semantic views
- How to build multi-page Streamlit dashboards in Snowflake
- How to use Snowflake's native GEOGRAPHY type for geospatial enrichment
- How to apply GNN techniques (message passing, link prediction) to supply chain risk

## Prerequisites

- Snowflake account with ACCOUNTADMIN role
- Cortex AI features enabled
- GPU compute pool support (GPU_NV_S instance family)
- External Access Integration support (**not available on trial accounts**)

## Quick Start

### Step 1: Run Setup

1. Open Snowsight: **Projects** → **Worksheets**
2. Click **+** to create a new SQL worksheet
3. Copy the contents of [`scripts/setup_gnn.sql`](sfguide-supply-chain-risk-intelligence-with-snowflake-main/scripts/setup_gnn.sql)
4. Paste and click **Run All**

This creates 20 setup steps: database, warehouse, compute pool, roles, input tables, synthetic data, geospatial enrichment, analytics views, GNN notebook, Streamlit app, semantic model, Cortex Agent, and Snowflake Intelligence integration.

### Step 2: Run the GNN Notebook

1. Navigate: **Projects** → **Notebooks** → `SUPPLY_CHAIN_RISK_GNN_NOTEBOOK`
2. Set your role to `SUPPLY_CHAIN_RISK_ROLE` (top-right role selector)
3. Click **Run All**

The GPU notebook will:
- Install PyTorch Geometric + cuGraph via pip (requires External Access Integration)
- Build a heterogeneous graph from ERP and trade data
- Run GPU-accelerated graph analytics (PageRank, Louvain, betweenness centrality)
- Train a GraphSAGE model for risk propagation and link prediction
- Write results to `RISK_SCORES_GNN`, `PREDICTED_LINKS_GNN`, and `BOTTLENECKS_GNN` tables

### Step 3: Access the Dashboard

> **Note:** Run the notebook first (Step 2) to populate risk scores, predicted links, and bottlenecks. The dashboard will show empty data without notebook execution.

Navigate: **Projects** → **Streamlit** → `GNN_SUPPLY_CHAIN_RISK_APP`

| Page | Description |
|------|-------------|
| **Home** | Supply chain overview with concentration risk visualization |
| **Executive Summary** | High-level risk KPIs and portfolio health score |
| **Exploratory Analysis** | Deep-dive into vendor and material risk distributions |
| **Supply Network** | Interactive graph visualization of the supply chain |
| **Tier-2 Analysis** | Predicted unknown dependencies with AI-generated risk assessments |
| **Scenario Simulator** | What-if analysis for regional disruptions and vendor failures |
| **Command Center** | Cortex Agent chat for natural language risk queries |
| **Risk Mitigation** | Prioritized action items with AI-guided mitigation strategies |
| **Geospatial Risk Map** | pydeck map with vendor locations, trade routes, and country choropleth |
| **About** | Architecture and methodology documentation |

### Step 4: Chat with the Agent

Navigate: **Snowflake Intelligence** → `SUPPLY_CHAIN_GNN_AGENT`

The agent has two tools:
1. **Cortex Analyst** (text-to-SQL via semantic view) for data questions
2. **Scenario analysis stored procedure** for what-if simulations

Try questions like:

```
What is our overall portfolio risk score?
Which suppliers have critical risk and where are they located?
Show me the top 5 bottlenecks by impact score
Which regions have the highest geopolitical risk?
What would happen if there was a disruption in China?
Simulate a vendor failure for V10001 with high severity
```

## Architecture

```
setup_gnn.sql (Steps 1-20)
  ├── Database, warehouse, compute pool, roles
  ├── Input tables: VENDORS, MATERIALS, BILL_OF_MATERIALS, PURCHASE_ORDERS, TRADE_DATA, REGIONS
  ├── Synthetic data generation (GENERATE_SYNTHETIC_DATA stored procedure)
  ├── Geospatial enrichment: VENDOR_LOCATIONS_ENRICHED, REGION_CENTROIDS, PORT_LOCATIONS, TRADE_ROUTE_DISTANCES
  ├── Analytics views: VW_VENDOR_RISK_GEOSPATIAL, VW_REGION_RISK_GEOSPATIAL, VW_TRADE_ROUTES_GEOSPATIAL
  ├── GNN notebook deployment (GPU compute pool, PyTorch Geometric)
  ├── Streamlit app deployment (10 pages)
  ├── Semantic view + Cortex Agent
  └── Snowflake Intelligence integration

GNN Notebook (run after setup)
  ├── Graph construction (vendors, materials, regions, trade entities)
  ├── RAPIDS cuGraph feature engineering (PageRank, community detection, betweenness centrality)
  ├── GraphSAGE training on GPU
  └── Output tables: RISK_SCORES_GNN, PREDICTED_LINKS_GNN, BOTTLENECKS_GNN
```

## Snowflake Features Used

- **GPU Notebooks** -- PyTorch Geometric + RAPIDS cuGraph on managed GPU compute pools
- **Cortex COMPLETE** -- AI-generated risk assessments and mitigation recommendations
- **Cortex Agent** -- Natural language queries via Cortex Analyst (text-to-SQL) + scenario analysis stored procedure
- **Semantic View** -- Business-friendly metadata layer over GNN output tables
- **Streamlit in Snowflake** -- 10-page interactive dashboard with dark theme and Polaris branding
- **Native GEOGRAPHY** -- ST_MAKEPOINT, ST_DISTANCE for geospatial enrichment and trade route analysis
- **Snowflake Intelligence** -- Agent available as a conversational assistant in Snowsight

## Synthetic Data Generation

Setup generates realistic offroad powersports supply chain data automatically via a Snowpark Python stored procedure -- no CSVs or external files required. `GENERATE_SYNTHETIC_DATA(42)` creates:

| Table | Rows | Description |
|-------|------|-------------|
| `REGIONS` | 9 | Global manufacturing regions with geopolitical risk scores |
| `VENDORS` | 50 | Tiered suppliers across 7 categories (chassis, engine, suspension, drivetrain, electronics, materials, generic) |
| `MATERIALS` | 26 | Finished goods (1), semi-finished (5), and raw materials (20) for a Trailblazer X4 side-by-side |
| `BILL_OF_MATERIALS` | 26 | Multi-level BOM relationships linking finished → semi-finished → raw materials |
| `PURCHASE_ORDERS` | 120 | Vendor-material orders with region-affinity weighting |
| `TRADE_DATA` | 150 | Customs/shipping records with hidden Tier-2 supplier patterns |

## What Gets Created

- **Database:** `SUPPLY_CHAIN_RISK`
- **Schema:** `SUPPLY_CHAIN_RISK`
- **Warehouse:** `SUPPLY_CHAIN_RISK_WH`
- **Role:** `SUPPLY_CHAIN_RISK_ROLE`
- **Compute Pool:** `SUPPLY_CHAIN_RISK_COMPUTE_POOL` (GPU_NV_S)
- **Tables:** 6 input + 4 geospatial + 3 GNN output = 13 tables
- **Views:** 4 analytics + 3 geospatial = 7 views
- **Notebook:** `SUPPLY_CHAIN_RISK_GNN_NOTEBOOK`
- **Streamlit:** `GNN_SUPPLY_CHAIN_RISK_APP`
- **Agent:** `SUPPLY_CHAIN_GNN_AGENT`
- **Semantic View:** `SUPPLY_CHAIN_RISK_GNN_SV`
- **Stored Procedures:** `GENERATE_SYNTHETIC_DATA`, `RUN_RISK_SCENARIO`
- **Semantic Model:** `supply_chain_risk_gnn.yaml` (on stage)

## Project Structure

```
├── README.md
├── docs/
│   ├── DEMO_SCRIPT.md                    Demo walkthrough script with timing guide
│   ├── TALKING_POINTS.md                 Technical talking points and deep dives
│   └── Snowflake_Marketplace_Data_Sources.pdf
└── sfguide-supply-chain-risk-intelligence-with-snowflake-main/
    ├── scripts/
    │   ├── setup_gnn.sql                 Full setup (Steps 1-20)
    │   ├── teardown.sql                  Drops all objects
    │   └── semantic_models/
    │       └── supply_chain_risk_gnn.yaml
    ├── notebooks/
    │   ├── gnn_supply_chain_risk.ipynb   GNN training notebook (GPU)
    │   └── environment.yml
    └── streamlit_gnn/
        ├── streamlit_app.py              Home page
        ├── .streamlit/config.toml        Dark theme (Polaris branding)
        ├── environment.yml
        ├── snowflake.yml
        ├── assets/
        │   └── countries_simple.geojson  Country boundaries for choropleth
        ├── pages/
        │   ├── 1_Executive_Summary.py
        │   ├── 2_Exploratory_Analysis.py
        │   ├── 3_Supply_Network.py
        │   ├── 4_Tier2_Analysis.py
        │   ├── 5_Scenario_Simulator.py
        │   ├── 6_Command_Center.py
        │   ├── 7_Risk_Mitigation.py
        │   ├── 8_Geospatial_Risk_Map.py
        │   └── 9_About.py
        ├── utils/
        │   ├── data_loader.py
        │   ├── risk_narratives.py
        │   └── sidebar.py
        └── components/
```

## Cleanup

1. Open Snowsight: **Projects** → **Worksheets**
2. Create a new SQL worksheet
3. Copy contents of [`scripts/teardown.sql`](sfguide-supply-chain-risk-intelligence-with-snowflake-main/scripts/teardown.sql)
4. Click **Run All**

## Conclusion

This platform transforms supply chain management from reactive firefighting to proactive resilience:

- Trains Graph Neural Networks with PyTorch Geometric on GPU-accelerated Snowflake Notebooks
- Propagates risk scores through multi-tier supplier networks via GraphSAGE message passing
- Discovers unknown Tier-2+ dependencies using link prediction on trade data patterns
- Identifies single points of failure and concentration risks before disruptions occur
- Maps geographic risk with native GEOGRAPHY types and pydeck visualization
- Enables natural language risk analysis via Cortex Agent with semantic view
- Delivers actionable insights through a 10-page Streamlit dashboard

## Legal Disclaimer

THE SOFTWARE IS PROVIDED "AS IS", WITHOUT WARRANTY OF ANY KIND, EXPRESS OR IMPLIED, INCLUDING BUT NOT LIMITED TO THE WARRANTIES OF MERCHANTABILITY, FITNESS FOR A PARTICULAR PURPOSE AND NONINFRINGEMENT. IN NO EVENT SHALL THE AUTHORS OR COPYRIGHT HOLDERS BE LIABLE FOR ANY CLAIM, DAMAGES OR OTHER LIABILITY, WHETHER IN AN ACTION OF CONTRACT, TORT OR OTHERWISE, ARISING FROM, OUT OF OR IN CONNECTION WITH THE SOFTWARE OR THE USE OR OTHER DEALINGS IN THE SOFTWARE.
