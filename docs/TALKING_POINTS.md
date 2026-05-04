# Supply Chain Risk Intelligence with Snowflake -- Talking Points

---

## The Big Picture: What Are We Analyzing?

We built an end-to-end **offroad powersports supply chain risk intelligence platform** that discovers hidden dependencies traditional BI can't see.

- **The problem**: A powersports manufacturer sources from 50+ vendors across 9 countries for a high-performance side-by-side UTV. Traditional dashboards show a diversified supplier base -- but that's an illusion. A single unknown Tier-2 rare earth magnet supplier in China (**Baotou Magnet Processing**) actually feeds all 50 of our vendors. If that supplier goes down, the whole supply chain collapses.
- **The insight**: Graph Neural Networks reveal that "diversified" doesn't mean "resilient." The GNN discovers hidden Tier-2+ relationships from trade data (bills of lading) that ERP systems don't capture, then propagates risk through the network to surface concentration risks and bottlenecks.
- **The geospatial layer**: Once we know *who* is risky, we add *where* -- mapping vendor locations, regional risk zones, and port-to-port trade routes to answer "if a typhoon hits East Asia or a coup disrupts rare earth mining in Congo is disrupted, what breaks?"

---

## Advanced Snowflake Features Used

### GPU-Accelerated Machine Learning
- **Snowflake Notebooks on GPU** -- runs a PyTorch Geometric Graph Neural Network (GraphSAGE) on a GPU compute pool (`GPU_NV_S`) directly inside Snowflake, no external ML infrastructure needed
- **RAPIDS cuGraph** -- GPU-accelerated graph analytics (PageRank, Louvain community detection, betweenness centrality, Jaccard similarity) for 10-100x speedup over CPU-based NetworkX
- **Link prediction** -- the GNN uses self-supervised learning (negative sampling + BCE loss) to predict unknown supplier-to-supplier relationships from trade data patterns
- **Risk propagation** -- combines base regional risk scores with GNN-learned network position (centrality, community membership) to generate a composite risk score per vendor

### Cortex AI
- **Cortex COMPLETE** -- generates natural-language risk assessments for each bottleneck supplier and AI-guided mitigation recommendations directly in the Streamlit app
- **Cortex Agent** -- a conversational interface with two tools: (1) Cortex Analyst text-to-SQL over a semantic model for structured queries, and (2) a scenario analysis stored procedure for what-if simulations
- **Cortex Analyst** -- semantic model YAML defining vendors, regions, risk scores, and bottlenecks with verified queries, enabling natural-language-to-SQL over the GNN output

### Geospatial
- **GEOGRAPHY type** -- native geospatial column type for vendor/port/region coordinates
- **ST_MAKEPOINT, ST_DISTANCE** -- great-circle distance calculations between ports for trade route distance estimation and transit time modeling
- **Geospatial views** -- `VW_VENDOR_RISK_GEOSPATIAL`, `VW_REGION_RISK_GEOSPATIAL`, `VW_TRADE_ROUTES_GEOSPATIAL` join GNN risk scores with lat/lon coordinates

### Platform
- **Streamlit in Snowflake** -- two full-featured apps (8-page main dashboard + geospatial map) running entirely inside Snowflake with zero external hosting
- **Snowpark Python** -- stored procedure generates synthetic but realistic supply chain data; enrichment script geocodes all entities server-side
- **External Access Integration** -- network rules allowing GPU notebook to pip install PyTorch/cuGraph from PyPI; optional Mapbox geocoding API plumbing
- **RBAC** -- dedicated `SUPPLY_CHAIN_RISK_ROLE` with least-privilege access to all objects
- **ThreadPoolExecutor parallelism** -- concurrent SQL query execution in Streamlit for ~67% faster page loads

---

## Walking Through the Main Streamlit App (8 Pages)

### Home Page -- "The Illusion of Diversity"
**Key talking point**: Start here. Show the traditional BI view -- bar charts of vendor distribution, spend analysis, material sourcing. Everything looks healthy and diversified. Then reveal the radial concentration graph that shows how a few nodes connect to everything. *"This is what your ERP tells you. The GNN tells a different story."*

### Page 1: Executive Summary
**Key talking point**: VP-level dashboard. Highlight the **spend-at-risk** metric -- joins purchase order values with GNN risk scores to show dollar exposure. The ROI calculator lets leadership model the business case: *"If we reduce disruption events by 30%, that's $X saved annually."*

### Page 2: Exploratory Analysis
**Key talking point**: The Sankey diagram shows the data pipeline -- ERP data + trade intelligence flowing into a knowledge graph, then through the GNN, producing risk scores, predicted links, and bottlenecks. The tier gap visualization reveals we only have direct relationships with Tier-1, but the GNN infers Tier-2+ from trade data.

### Page 3: Supply Network
**Key talking point**: The interactive network graph is the star. Solid edges are known supplier relationships; **dashed edges are GNN-predicted links** from trade data. Color = risk. The BOM treemap shows the Trailblazer X4 vehicle decomposition. The 3D globe map shows geographic concentration -- *"See those tall red columns in China? That's where 60% of our supply chain sits."*

### Page 4: Tier-2 Analysis (AI-Powered)
**Key talking point**: This is where Cortex COMPLETE shines. Each bottleneck supplier gets an **AI-generated risk assessment** analyzing its network position, dependency count, and impact score. Show the ego-centric graph for "Baotou Magnet Processing" -- *"This one node in China connects to all 50 of our vendors. The GNN found it from shipping data our ERP never captured."* The predicted links table with probability slider shows model confidence.

### Page 5: Scenario Simulator
**Key talking point**: Interactive what-if analysis. Select "Australia" as disrupted region -- watch cascading impacts light up: affected vendors, materials at risk (chromoly steel tubing), downstream finished products impacted via recursive BOM traversal. Shows alternative suppliers. *"If Australia has export restrictions tomorrow, here's exactly what breaks and here are your backup options."*

### Page 6: Command Center
**Key talking point**: Operational mode. Active alerts from GNN risk scores, watchlist of high-risk suppliers, action tracker. This is what the supply chain team would use daily. *"The GNN runs periodically, surfaces new risks, and this command center makes them actionable."*

### Page 7: Risk Mitigation
**Key talking point**: The Altair priority matrix plots every vendor on impact vs. probability axes with four quadrants (Critical/Manage/Monitor/Accept). Each recommended action gets **AI-generated guidance** via Cortex COMPLETE. The chat assistant answers structured queries about the data. *"Which suppliers should I dual-source first? The matrix tells you, and the AI explains why."*

### Page 8: About
**Key talking point**: Architecture documentation. Show the heterogeneous graph structure (4 node types, 4+ edge types), the GraphSAGE message-passing math, and the self-supervised training approach. Good for technical audiences who want to understand *how* the GNN works.

---

## Walking Through the Geospatial Risk Map

### Opening the Map
**Key talking point**: *"Now that the GNN has told us who is risky, let's see where the risk lives."* The pydeck map shows three layers simultaneously:
- **Region circles** (large, semi-transparent) -- sized and colored by regional base risk score
- **Vendor scatter points** -- colored by GNN risk category (red=Critical, orange=High, yellow=Medium, green=Low), sized by risk score
- **Trade route arcs** -- blue gradient lines showing port-to-port material flows with value data

### Sidebar Filters
**Key talking point**: Filter by risk category, region, vendor tier. Toggle trade routes on/off. The filters are interactive and update the map in real time. *"I only want to see Critical and High risk vendors in East Asia -- done."*

### Disruption Scenario
**Key talking point**: Select a region to disrupt (e.g., "Australia"). Affected vendors turn **magenta** -- not just vendors physically in Australia, but all downstream vendors connected through bottleneck dependencies (via LATERAL FLATTEN on the BOTTLENECKS table). *"Disrupting Australia doesn't just affect Australian suppliers -- it cascades to 12 vendors in 5 countries."*

### Hover Tooltips
**Key talking point**: Hover on any element for context-aware detail -- vendor name/risk/location for scatter points, region name/risk score/vendor count for region circles, shipper/consignee/material/value for trade arcs.

### Export and Details
**Key talking point**: Expand "Vendor Details" for a filterable data table. "Export for Kepler.gl" downloads GeoJSON for advanced 3D visualization. "Trade Route Distances" shows great-circle distances and estimated sea transit times between ports.

---

## How This Could Be Extended

- **Cortex Search** -- ingest supplier contracts, trade compliance docs, or ESG reports and let users search them alongside the risk dashboard
- **Dynamic Tables** -- replace batch GNN scoring with incremental pipelines that auto-refresh risk scores as new purchase orders and trade data arrive
- **Snowflake ML FORECAST** -- time-series forecasting on historical risk scores to predict which regions are trending toward disruption before it happens
- **Snowflake Marketplace** -- join in real-time weather, shipping delay, or geopolitical risk datasets to enrich the model with live signals
- **Mapbox integration** -- the external access plumbing is already built; enable it for real-time geocoding and isochrone analysis (which ports are reachable within X hours?)
- **Kepler.gl** -- the GeoJSON export is built; analysts can do ad-hoc 3D visualizations, temporal playback of trade flows, and custom layer styling
- **Cortex Agents + Slack** -- surface the conversational agent in Slack so procurement teams can ask *"which tier-1 vendors in Asia have the highest disruption risk?"* without opening Snowsight

---

## Deep Dive: How the Graph Neural Network Works

### Execution Model -- Batch Inference in a Snowflake Notebook

The GNN runs in a **Snowflake Notebook on a GPU compute pool** (`GPU_NV_S`). There is no always-on ML service -- it's a batch inference pattern: run the notebook, write scores to tables, consume via SQL and Streamlit.

### Step-by-Step Pipeline

1. **Environment setup** -- the notebook installs PyTorch Geometric and RAPIDS cuGraph via External Access Integration (pip from PyPI and NVIDIA indexes). No external ML infrastructure needed.

2. **Data loading** -- the 6 input tables (VENDORS, MATERIALS, REGIONS, PURCHASE_ORDERS, TRADE_DATA, BILL_OF_MATERIALS) are loaded into pandas via Snowpark `session.table().to_pandas()`.

3. **GPU graph analytics (cuGraph)** -- a unified graph is built on the GPU using RAPIDS cuGraph for fast classical graph analytics:
   - **PageRank** -- identifies the most influential suppliers in the network
   - **Louvain community detection** -- finds clusters of tightly-coupled suppliers
   - **Betweenness centrality** -- surfaces bottleneck nodes that sit on many shortest paths
   - **Jaccard similarity** -- generates link prediction candidates based on shared neighbors
   - **SSSP (Single-Source Shortest Path)** -- models risk propagation paths from high-risk regions

4. **Heterogeneous graph construction (PyTorch Geometric)** -- a `HeteroData` object is built with:
   - **4 node types**: vendor (features: financial health, tier, country one-hot), material (criticality, group one-hot), region (4 risk profile dimensions), external (trade volume, frequency)
   - **4+ edge types**: SUPPLIES, COMPONENT_OF, LOCATED_IN, SHIPS_TO (plus reverse edges via `ToUndirected`)

5. **GraphSAGE training** -- a heterogeneous GraphSAGE model (`HeteroConv` with `SAGEConv` per edge type) is trained with self-supervised link prediction:
   - **200 epochs**, BCE loss, negative sampling
   - The model learns node embeddings by aggregating neighbor features through message passing
   - A dot-product decoder predicts link probability between external trade entities and known vendors -- this is how the GNN discovers hidden Tier-2 relationships from shipping data that ERP systems don't capture

6. **Risk score propagation** -- composite risk scores are generated per vendor by combining:
   - Base regional risk (geopolitical, natural disaster, infrastructure)
   - GNN-learned network centrality (how connected/critical is this node?)
   - Community membership (is this vendor in a high-risk cluster?)
   - The output is a risk score (0-1) and category (CRITICAL/HIGH/MEDIUM/LOW)

7. **Bottleneck detection** -- nodes with high betweenness centrality and high in-degree on SHIPS_TO edges are flagged as single points of failure (e.g., "Baotou Magnet Processing" in China)

### Output: 3 Relational Tables

The notebook writes results back to Snowflake as plain relational tables:

| Table | Key Columns | Rows |
|-------|-------------|------|
| `RISK_SCORES` | VENDOR_ID, RISK_SCORE, RISK_CATEGORY, CONFIDENCE | 86 |
| `PREDICTED_LINKS` | SOURCE_NODE, TARGET_NODE, PROBABILITY, LINK_TYPE | 460 |
| `BOTTLENECKS` | NODE_ID, IMPACT_SCORE, DEPENDENT_NODES (VARIANT array) | 10 |

### Everything Downstream is Just SQL

The Streamlit apps, geospatial views, Cortex Agent, and all analytics consume these 3 output tables joined with the 6 input tables. There is no ML at query time -- the GNN has already materialized its knowledge into the relational layer.

This means the notebook can be re-run on a schedule (e.g., weekly as new trade data arrives) and all downstream dashboards automatically reflect updated risk scores without any code changes.

---

## More Info: Extending with CARTO

Snowflake's native geospatial (GEOGRAPHY, ST_MAKEPOINT, ST_DISTANCE, H3) handles storage, spatial joins, and basic distance calculations well. For production-scale supply chain geospatial, **CARTO running on Snowflake** fills the gaps:

- **Real-world routing** -- actual sea/road route distances and transit times via TomTom/HERE integration, replacing our great-circle approximations
- **Isochrone analysis** -- "which vendors are within 4 hours of this port by road?" as travel-time polygons, not straight-line radius
- **Spatial statistics** -- Getis-Ord hotspot detection and Moran's I to statistically confirm risk clustering, not just "I see red dots near each other"
- **Scalable visualization** -- tiled rendering for 100K+ points, animated flow maps, true choropleth with admin boundaries (our demo uses circle proxies)
- **Data enrichment** -- 11K+ spatial datasets (flood zones, port capacity, political stability) via CARTO Data Observatory, accessible in SQL without sourcing externally
- **H3/Quadbin analytics** -- spatial indexing and aggregation at scale (e.g., aggregate millions of shipments to H3 hexagons with risk-weighted scoring) via Analytics Toolbox UDFs that run directly in Snowflake

CARTO's Analytics Toolbox installs as SQL UDFs/procedures inside Snowflake -- data never leaves the platform. For this demo the native tooling is sufficient; for production with real data volumes and executive-facing map dashboards, CARTO is the natural next step.
