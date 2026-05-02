# 🚚 LogistiQ AI — Enterprise Supply Chain Intelligence Platform

A comprehensive, AI-powered supply chain management simulation built with Streamlit.

## Features

| Page | Description |
|------|-------------|
| **Dashboard** | Executive KPI overview, demand forecast, AI recommendations |
| **Real-Time Operations** | Live shipment map, Gantt timeline, delay intelligence |
| **Warehouse Management** | Inventory matrix, stockout risk heatmap, replenishment |
| **Route Planning** | Route optimizer, load balancing, backhaul detection |
| **Analytics** | Trends, carrier scorecards, bottleneck analysis, cost deep-dive |
| **Scenarios** | What-if modeling with side-by-side comparison & reports |

## Quick Start

```bash
# 1. Clone / download the project
cd logistics_app

# 2. Install dependencies
pip install -r requirements.txt

# 3. Run the app
streamlit run streamlit_app.py
```

## Architecture

```
logistics_app/
├── streamlit_app.py          # Main dashboard entry point
├── simulation.py             # Data generation engine
├── requirements.txt
├── .streamlit/
│   └── config.toml           # Theme & branding
└── pages/
    ├── 02_Real_Time_Operations.py
    ├── 03_Warehouse_Management.py
    ├── 04_Route_Planning.py
    ├── 05_Analytics.py
    └── 06_Scenarios.py
```

## Simulation Engine

The data engine (`simulation.py`) generates realistic, correlated logistics data:

- **Shipments**: Poisson-distributed volumes with seasonal multipliers, Weibull-based delays, weather impacts
- **Inventory**: Zipf-distributed SKU popularity, safety stock calculations, ABC classification
- **Carriers**: Performance metrics with week-over-week variance
- **Demand**: Seasonal patterns with trend modeling and confidence intervals

## Customization

Edit `CONFIG` in `simulation.py`:

```python
CONFIG = {
    "NUM_WAREHOUSES": 5,    # Scale up for larger networks
    "NUM_TRUCKS": 50,
    "SKU_COUNT": 200,        # Increase for richer ABC analysis
    "NUM_CARRIERS": 8,
}
```
