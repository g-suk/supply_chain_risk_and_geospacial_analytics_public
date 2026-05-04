# Plan: Repository Cleanup and Organization

## Context

The project directory `Geospacial_for_ machine_learning/` started as a standalone geospatial extension project. Over time, the geospatial page was integrated into the main supply chain risk app inside `sfguide-supply-chain-risk-intelligence-with-snowflake-main/`. This left behind orphan files at the root that are no longer needed, plus stale Snowflake objects from the old standalone app.

### Current state

```
Geospacial_for_ machine_learning/
  .snowflake/cortex/plans/          <-- 3 old CoCo plan files (dev artifacts)
  9_Geospatial_Risk_Map.py          <-- OLD standalone page (now integrated as pages/8_)
  streamlit_app.py                  <-- OLD standalone Streamlit app entry point
  sidebar_update.py                 <-- OLD integration instructions (applied long ago)
  enrichment_snowpark.py            <-- OLD Snowpark script (data now in tables)
  GEOSPATIAL_EXTENSION_COMBINED.txt <-- OLD combined setup instructions
  geospatial_setup.sql              <-- OLD SQL setup (not in setup_gnn.sql yet)
  environment.yml                   <-- OLD standalone env (main app has its own)
  prompt.md                         <-- Original CoCo prompt for geospatial work
  polaris logo.png                  <-- Duplicate (already in streamlit_gnn/assets/)
  README.md                         <-- Describes old standalone project
  DEMO_SCRIPT.md                    <-- Keep, but move to docs/
  TALKING_POINTS.md                 <-- Keep, but move to docs/
  Snowflake_Marketplace_Data_Sources.pdf  <-- Keep, but move to docs/
  sfguide-supply-chain-risk-intelligence-with-snowflake-main/  <-- THE actual project
```

Snowflake also has stale objects:
- `GEOSPATIAL_RISK_MAP_APP` (old standalone Streamlit app)
- `GEOSPATIAL_APP_STAGE` (old standalone app stage)

### Proposed clean state

```
Geospacial_for_ machine_learning/
  README.md                          <-- NEW unified README
  docs/
    DEMO_SCRIPT.md
    TALKING_POINTS.md
    Snowflake_Marketplace_Data_Sources.pdf
  sfguide-supply-chain-risk-intelligence-with-snowflake-main/
    .gitignore
    README.md
    LICENSE, LEGAL.md
    scripts/
      setup_gnn.sql                  <-- now includes geospatial setup steps
      teardown.sql
      semantic_models/supply_chain_risk_gnn.yaml
    notebooks/
      environment.yml
      gnn_supply_chain_risk.ipynb
    streamlit_gnn/
      .streamlit/config.toml
      streamlit_app.py
      environment.yml, snowflake.yml
      assets/
        countries_simple.geojson
        polaris_logo.png
      components/__init__.py
      pages/1-9 .py files
      utils/ (data_loader, risk_narratives, sidebar, __init__)
```

## Implementation Steps

### Step 1: Delete orphan files from root

Remove these 8 files that are leftovers from the standalone geospatial project:

| File | Why it's safe to delete |
|------|------------------------|
| `9_Geospatial_Risk_Map.py` | Superseded by `streamlit_gnn/pages/8_Geospatial_Risk_Map.py` |
| `streamlit_app.py` | Old standalone entry point; main app is `streamlit_gnn/streamlit_app.py` |
| `sidebar_update.py` | One-time integration instructions, already applied |
| `enrichment_snowpark.py` | Ran once to populate geo tables; data already in Snowflake |
| `GEOSPATIAL_EXTENSION_COMBINED.txt` | Combined instructions doc, content folded into project |
| `geospatial_setup.sql` | Will be consolidated into `setup_gnn.sql` in Step 3 |
| `environment.yml` | Old standalone env; main app has `streamlit_gnn/environment.yml` |
| `prompt.md` | Original CoCo prompt, development artifact |

### Step 2: Delete duplicate logo from root

`polaris logo.png` at root is already copied to `streamlit_gnn/assets/polaris_logo.png`. Delete the root copy.

### Step 3: Consolidate geospatial SQL into setup_gnn.sql

Add a new step (e.g., "STEP 20: GEOSPATIAL ENRICHMENT") to [setup_gnn.sql](sfguide-supply-chain-risk-intelligence-with-snowflake-main/scripts/setup_gnn.sql) containing:
- `CREATE TABLE` for `VENDOR_LOCATIONS_ENRICHED`, `REGION_CENTROIDS`, `PORT_LOCATIONS`, `TRADE_ROUTE_DISTANCES`
- `CREATE VIEW` for `VW_VENDOR_RISK_GEOSPATIAL`, `VW_REGION_RISK_GEOSPATIAL`, `VW_TRADE_ROUTES_GEOSPATIAL`
- The enrichment INSERT/MERGE logic from `enrichment_snowpark.py` translated to pure SQL (or keep as a stored procedure call)

Source: [geospatial_setup.sql](geospatial_setup.sql) (301 lines) and [enrichment_snowpark.py](enrichment_snowpark.py) (264 lines).

### Step 4: Move demo docs into docs/ folder

```
mkdir docs/
mv DEMO_SCRIPT.md docs/
mv TALKING_POINTS.md docs/
mv Snowflake_Marketplace_Data_Sources.pdf docs/
```

### Step 5: Update root README.md

Replace the current root `README.md` (which describes the old standalone geospatial extension) with a unified README covering:
- Project overview (supply chain risk intelligence with GNN + geospatial + Cortex Agent)
- Prerequisites (Snowflake account, GPU compute pool, etc.)
- Setup steps: run `setup_gnn.sql`, run notebook, open app
- File structure overview
- Links to `docs/DEMO_SCRIPT.md` and `docs/TALKING_POINTS.md`

### Step 6: Drop stale Snowflake objects

```sql
DROP STREAMLIT IF EXISTS SUPPLY_CHAIN_RISK.SUPPLY_CHAIN_RISK.GEOSPATIAL_RISK_MAP_APP;
DROP STAGE IF EXISTS SUPPLY_CHAIN_RISK.SUPPLY_CHAIN_RISK.GEOSPATIAL_APP_STAGE;
```

These are from the old standalone geospatial app. The geospatial page is now part of `GNN_SUPPLY_CHAIN_RISK_APP`.

### Step 7: Clean up .snowflake/cortex/plans/

Delete the 3 `.plan.md` files in `.snowflake/cortex/plans/`. These are CoCo development artifacts, not part of the deliverable:
- `geospatial-supply-chain-extension.plan.md`
- `geospatial-supply-chain-v2.plan.md`
- `powersports-data-reskin.plan.md`

## Verification

1. After cleanup, confirm only the expected files remain: `ls -R` the project
2. Run `setup_gnn.sql` through step 20 on a fresh schema to confirm geospatial setup works
3. Confirm the main Streamlit app still loads (it's already deployed and working)
4. Confirm `GEOSPATIAL_RISK_MAP_APP` and `GEOSPATIAL_APP_STAGE` no longer exist in Snowflake

## Critical Files

- [setup_gnn.sql](sfguide-supply-chain-risk-intelligence-with-snowflake-main/scripts/setup_gnn.sql) - Must be edited to add geospatial setup step
- [geospatial_setup.sql](geospatial_setup.sql) - Source SQL to consolidate (then delete)
- [enrichment_snowpark.py](enrichment_snowpark.py) - Source enrichment logic to consolidate (then delete)
- [README.md](README.md) - Must be rewritten for unified project
- [DEMO_SCRIPT.md](DEMO_SCRIPT.md) - Moves to docs/ (no content changes)
