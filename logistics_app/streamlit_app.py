"""
LogistiQ AI — Enterprise Supply Chain Intelligence Platform
Main entry point / Dashboard
"""
import streamlit as st
import pandas as pd
import numpy as np
import plotly.express as px
import plotly.graph_objects as go
from plotly.subplots import make_subplots
from datetime import datetime, timedelta
import time

# ─── Page Config ────────────────────────────────────────────────────────────────
st.set_page_config(
    page_title="LogistiQ AI",
    page_icon="🚚",
    layout="wide",
    initial_sidebar_state="expanded",
)

# ─── Shared State Initialization ────────────────────────────────────────────────
if "start_date" not in st.session_state:
    st.session_state.start_date = datetime.now() - timedelta(days=30)
if "end_date" not in st.session_state:
    st.session_state.end_date = datetime.now()
if "data_loaded" not in st.session_state:
    st.session_state.data_loaded = False
if "sim_speed" not in st.session_state:
    st.session_state.sim_speed = 1
if "auto_refresh" not in st.session_state:
    st.session_state.auto_refresh = False

# ─── Styles ─────────────────────────────────────────────────────────────────────
st.markdown("""
<style>
@import url('https://fonts.googleapis.com/css2?family=Space+Grotesk:wght@300;400;500;600;700&family=JetBrains+Mono:wght@400;600&display=swap');

:root {
    --navy: #0A1628;
    --navy-light: #112240;
    --teal: #00D4AA;
    --teal-dim: #00A88A;
    --amber: #FFB830;
    --crimson: #FF4757;
    --violet: #7B5EA7;
    --ice: #E8F4F8;
    --text-primary: #E2E8F0;
    --text-muted: #8892A4;
    --border: rgba(0,212,170,0.15);
    --card-bg: rgba(17,34,64,0.9);
    --glass: rgba(255,255,255,0.03);
}

html, body, [class*="css"], .stApp {
    font-family: 'Space Grotesk', sans-serif !important;
    background: var(--navy) !important;
    color: var(--text-primary) !important;
}

/* Sidebar */
[data-testid="stSidebar"] {
    background: var(--navy-light) !important;
    border-right: 1px solid var(--border) !important;
}
[data-testid="stSidebar"] * { color: var(--text-primary) !important; }

/* Metric cards */
[data-testid="metric-container"] {
    background: var(--card-bg) !important;
    border: 1px solid var(--border) !important;
    border-radius: 12px !important;
    padding: 16px !important;
    backdrop-filter: blur(10px) !important;
}
[data-testid="stMetricValue"] {
    font-size: 1.8rem !important;
    font-weight: 700 !important;
    color: var(--teal) !important;
}
[data-testid="stMetricLabel"] {
    font-size: 0.75rem !important;
    color: var(--text-muted) !important;
    text-transform: uppercase !important;
    letter-spacing: 0.08em !important;
}
[data-testid="stMetricDelta"] { font-size: 0.8rem !important; }

/* Buttons */
.stButton > button {
    background: linear-gradient(135deg, var(--teal), var(--teal-dim)) !important;
    color: var(--navy) !important;
    font-weight: 700 !important;
    border: none !important;
    border-radius: 8px !important;
    font-family: 'Space Grotesk', sans-serif !important;
    letter-spacing: 0.03em !important;
    transition: all 0.2s ease !important;
}
.stButton > button:hover {
    transform: translateY(-1px) !important;
    box-shadow: 0 8px 25px rgba(0,212,170,0.3) !important;
}

/* Selectbox / inputs */
.stSelectbox, .stMultiSelect, .stDateInput, .stSlider {
    color: var(--text-primary) !important;
}
[data-baseweb="select"] { background: var(--navy-light) !important; }
[data-baseweb="input"] { background: var(--navy-light) !important; }

/* Tabs */
[data-baseweb="tab-list"] {
    background: var(--navy-light) !important;
    border-radius: 10px !important;
    padding: 4px !important;
    gap: 4px !important;
}
[data-baseweb="tab"] {
    background: transparent !important;
    color: var(--text-muted) !important;
    border-radius: 8px !important;
    font-weight: 500 !important;
}
[aria-selected="true"][data-baseweb="tab"] {
    background: var(--teal) !important;
    color: var(--navy) !important;
}

/* Expander */
[data-testid="stExpander"] {
    background: var(--card-bg) !important;
    border: 1px solid var(--border) !important;
    border-radius: 10px !important;
}

/* Tables / DataFrames */
[data-testid="stDataFrame"] { border-radius: 10px !important; }

/* Custom card */
.kpi-card {
    background: var(--card-bg);
    border: 1px solid var(--border);
    border-radius: 14px;
    padding: 20px 24px;
    backdrop-filter: blur(10px);
    transition: border-color 0.2s;
}
.kpi-card:hover { border-color: var(--teal); }

.rec-card {
    background: var(--card-bg);
    border-left: 4px solid var(--teal);
    border-radius: 0 12px 12px 0;
    padding: 16px 20px;
    margin-bottom: 12px;
}
.rec-card.critical { border-left-color: var(--crimson); }
.rec-card.high { border-left-color: var(--amber); }
.rec-card.medium { border-left-color: var(--violet); }
.rec-card.low { border-left-color: var(--teal); }

.status-badge {
    display: inline-block;
    padding: 2px 10px;
    border-radius: 20px;
    font-size: 0.72rem;
    font-weight: 600;
    letter-spacing: 0.05em;
}
.badge-delivered { background: rgba(0,212,170,0.15); color: var(--teal); }
.badge-transit { background: rgba(255,184,48,0.15); color: var(--amber); }
.badge-delayed { background: rgba(255,71,87,0.15); color: var(--crimson); }
.badge-scheduled { background: rgba(123,94,167,0.15); color: var(--violet); }

h1, h2, h3 { color: var(--text-primary) !important; }
hr { border-color: var(--border) !important; }

.section-header {
    font-size: 0.7rem;
    font-weight: 600;
    letter-spacing: 0.12em;
    text-transform: uppercase;
    color: var(--teal);
    margin-bottom: 12px;
    padding-bottom: 8px;
    border-bottom: 1px solid var(--border);
}

/* Plotly chart backgrounds */
.js-plotly-plot { border-radius: 12px !important; }
</style>
""", unsafe_allow_html=True)


# ─── Data Loading ────────────────────────────────────────────────────────────────
@st.cache_data(ttl=300, show_spinner=False)
def load_all_data(start_str: str, end_str: str):
    from simulation import (generate_shipments, generate_inventory,
                             generate_orders, generate_carrier_performance,
                             generate_demand_forecast, compute_kpis,
                             generate_ai_recommendations, compute_emissions, get_seed)
    start = datetime.fromisoformat(start_str)
    end = datetime.fromisoformat(end_str)
    seed = get_seed(f"{start_str}:{end_str}")
    
    shipments = generate_shipments(start, end, seed)
    inventory = generate_inventory(seed)
    orders = generate_orders(start, end, seed)
    carriers = generate_carrier_performance(start, end, seed)
    forecast = generate_demand_forecast(start, end, seed)
    kpis = compute_kpis(shipments, inventory, orders)
    recs = generate_ai_recommendations(inventory, shipments)
    emissions = compute_emissions(shipments)
    
    return {
        "shipments": shipments,
        "inventory": inventory,
        "orders": orders,
        "carriers": carriers,
        "forecast": forecast,
        "kpis": kpis,
        "recommendations": recs,
        "emissions": emissions,
    }


# ─── Sidebar ─────────────────────────────────────────────────────────────────────
with st.sidebar:
    st.markdown("""
    <div style="display:flex;align-items:center;gap:10px;padding:8px 0 20px">
        <span style="font-size:2rem">🚚</span>
        <div>
            <div style="font-size:1.2rem;font-weight:700;color:#00D4AA;letter-spacing:-0.02em">LogistiQ<span style="color:#E2E8F0"> AI</span></div>
            <div style="font-size:0.65rem;color:#8892A4;letter-spacing:0.1em;text-transform:uppercase">Supply Chain Intelligence</div>
        </div>
    </div>
    """, unsafe_allow_html=True)
    
    st.markdown('<div class="section-header">Time Range</div>', unsafe_allow_html=True)
    
    col1, col2 = st.columns(2)
    with col1:
        start_date = st.date_input("From", value=st.session_state.start_date.date(), key="sd")
    with col2:
        end_date = st.date_input("To", value=st.session_state.end_date.date(), key="ed")
    
    preset = st.selectbox("Quick Range", ["Last 30 Days", "Last 7 Days", "Last 90 Days", "This Month", "Custom"])
    if preset == "Last 7 Days":
        start_date = (datetime.now() - timedelta(days=7)).date()
        end_date = datetime.now().date()
    elif preset == "Last 90 Days":
        start_date = (datetime.now() - timedelta(days=90)).date()
        end_date = datetime.now().date()
    elif preset == "Last 30 Days":
        start_date = (datetime.now() - timedelta(days=30)).date()
        end_date = datetime.now().date()
    
    st.markdown('<div class="section-header" style="margin-top:16px">Simulation Controls</div>', unsafe_allow_html=True)
    auto_refresh = st.toggle("Live Updates", value=st.session_state.auto_refresh)
    st.session_state.auto_refresh = auto_refresh
    sim_speed = st.select_slider("Playback Speed", options=["0.5x", "1x", "2x", "5x", "10x"], value="1x")
    
    st.markdown('<div class="section-header" style="margin-top:16px">Filters</div>', unsafe_allow_html=True)
    from simulation import WAREHOUSE_DATA, CARRIER_DATA, CONFIG
    
    regions = st.multiselect("Regions", CONFIG["REGIONS"], default=CONFIG["REGIONS"])
    carrier_filter = st.multiselect("Carriers", [c["name"] for c in CARRIER_DATA],
                                    default=[c["name"] for c in CARRIER_DATA])
    
    st.markdown("---")
    st.markdown(f"""
    <div style="font-size:0.7rem;color:#8892A4;text-align:center">
        v2.4.1 · Data refreshed<br>{datetime.now().strftime('%H:%M:%S')}
    </div>
    """, unsafe_allow_html=True)

# ─── Load Data ──────────────────────────────────────────────────────────────────
with st.spinner("🔄 Synchronizing supply chain data..."):
    data = load_all_data(
        start_date.isoformat() if hasattr(start_date, 'isoformat') else str(start_date),
        end_date.isoformat() if hasattr(end_date, 'isoformat') else str(end_date),
    )

shipments = data["shipments"]
inventory = data["inventory"]
orders = data["orders"]
carriers = data["carriers"]
forecast = data["forecast"]
kpis = data["kpis"]
recommendations = data["recommendations"]
emissions = data["emissions"]

# Apply filters
if regions:
    shipments = shipments[shipments["region"].isin(regions)]
    orders = orders[orders["region"].isin(regions)]
if carrier_filter:
    shipments = shipments[shipments["carrier_name"].isin(carrier_filter)]

# ─── Dashboard Header ────────────────────────────────────────────────────────────
st.markdown("""
<div style="display:flex;align-items:center;justify-content:space-between;margin-bottom:8px">
    <div>
        <h1 style="margin:0;font-size:1.8rem;font-weight:700;letter-spacing:-0.03em">
            Executive Dashboard
        </h1>
        <p style="margin:0;color:#8892A4;font-size:0.85rem">
            Real-time supply chain intelligence · AI-powered insights
        </p>
    </div>
    <div style="text-align:right;font-size:0.75rem;color:#8892A4">
        <div style="color:#00D4AA;font-weight:600">● LIVE</div>
        <div>Last sync: just now</div>
    </div>
</div>
""", unsafe_allow_html=True)

# ─── KPI Row ─────────────────────────────────────────────────────────────────────
st.markdown('<div class="section-header">Key Performance Indicators</div>', unsafe_allow_html=True)

k1, k2, k3, k4, k5, k6 = st.columns(6)
k1.metric("On-Time Delivery", f"{kpis['on_time_delivery']}%", 
          delta=f"{kpis['on_time_delivery']-91:.1f}% vs target", delta_color="normal")
k2.metric("Fill Rate", f"{kpis['fill_rate']}%", 
          delta=f"{kpis['fill_rate']-95:.1f}% vs target", delta_color="normal")
k3.metric("Stockout Risks", f"{kpis['stockout_risks']}", 
          delta="-3 vs last week", delta_color="inverse")
k4.metric("Inventory Turns", f"{kpis['inventory_turnover']}x/yr",
          delta="+0.8 vs last period", delta_color="normal")
k5.metric("Active Shipments", f"{kpis['active_shipments']:,}")
k6.metric("Delay Rate", f"{kpis['delay_rate']}%",
          delta=f"{3.2-kpis['delay_rate']:.1f}% vs target", delta_color="normal")

st.markdown("---")

# ─── Main Content ────────────────────────────────────────────────────────────────
left_col, right_col = st.columns([3, 2])

with left_col:
    st.markdown('<div class="section-header">Shipment Volume & On-Time Performance</div>', unsafe_allow_html=True)
    
    if not shipments.empty:
        daily = shipments.groupby(shipments["planned_departure"].dt.date).agg(
            total=("shipment_id", "count"),
            on_time=("on_time", "sum"),
            delayed=("delay_hours", lambda x: (x > 2).sum()),
            avg_cost=("cost_usd", "mean"),
        ).reset_index()
        daily.columns = ["date", "total", "on_time", "delayed", "avg_cost"]
        daily["on_time_pct"] = (daily["on_time"] / daily["total"] * 100).round(1)
        
        fig = make_subplots(specs=[[{"secondary_y": True}]])
        fig.add_trace(go.Bar(
            x=daily["date"], y=daily["total"],
            name="Total Shipments",
            marker_color="rgba(0,212,170,0.25)",
            marker_line_color="rgba(0,212,170,0.6)",
            marker_line_width=1,
        ), secondary_y=False)
        fig.add_trace(go.Bar(
            x=daily["date"], y=daily["delayed"],
            name="Delayed",
            marker_color="rgba(255,71,87,0.4)",
        ), secondary_y=False)
        fig.add_trace(go.Scatter(
            x=daily["date"], y=daily["on_time_pct"],
            name="On-Time %",
            line=dict(color="#FFB830", width=2.5),
            mode="lines+markers",
            marker=dict(size=4),
        ), secondary_y=True)
        
        fig.update_layout(
            plot_bgcolor="rgba(0,0,0,0)",
            paper_bgcolor="rgba(0,0,0,0)",
            font=dict(family="Space Grotesk", color="#8892A4"),
            legend=dict(orientation="h", y=1.1, x=0, bgcolor="rgba(0,0,0,0)", font=dict(size=11)),
            margin=dict(l=0, r=0, t=30, b=0),
            height=280,
            barmode="stack",
            hovermode="x unified",
        )
        fig.update_yaxes(gridcolor="rgba(255,255,255,0.06)", secondary_y=False)
        fig.update_yaxes(title_text="On-Time %", secondary_y=True, showgrid=False,
                         ticksuffix="%", range=[60, 100])
        fig.update_xaxes(showgrid=False)
        st.plotly_chart(fig, use_container_width=True)
    
    # Demand Forecast
    st.markdown('<div class="section-header" style="margin-top:4px">Demand Forecast</div>', unsafe_allow_html=True)
    
    if not forecast.empty:
        hist = forecast[~forecast["is_future"]]
        fut = forecast[forecast["is_future"]]
        
        fig2 = go.Figure()
        fig2.add_trace(go.Scatter(
            x=hist["date"], y=hist["actual"],
            name="Actual", line=dict(color="#00D4AA", width=2),
            fill="tozeroy", fillcolor="rgba(0,212,170,0.05)",
        ))
        fig2.add_trace(go.Scatter(
            x=forecast["date"], y=forecast["forecast"],
            name="Forecast", line=dict(color="#7B5EA7", width=2, dash="dot"),
        ))
        fig2.add_trace(go.Scatter(
            x=pd.concat([forecast["date"], forecast["date"][::-1]]),
            y=pd.concat([forecast["upper_bound"], forecast["lower_bound"][::-1]]),
            fill="toself", fillcolor="rgba(123,94,167,0.08)",
            line=dict(color="rgba(0,0,0,0)"), showlegend=False, name="CI",
        ))
        fig2.add_vrect(
            x0=forecast[forecast["is_future"]]["date"].min(),
            x1=forecast["date"].max(),
            fillcolor="rgba(123,94,167,0.04)",
            line_width=0,
            annotation_text="Forecast →",
            annotation_position="top left",
            annotation_font=dict(color="#7B5EA7", size=11),
        )
        fig2.update_layout(
            plot_bgcolor="rgba(0,0,0,0)",
            paper_bgcolor="rgba(0,0,0,0)",
            font=dict(family="Space Grotesk", color="#8892A4"),
            legend=dict(orientation="h", y=1.1, x=0, bgcolor="rgba(0,0,0,0)", font=dict(size=11)),
            margin=dict(l=0, r=0, t=30, b=0),
            height=240,
            hovermode="x unified",
        )
        fig2.update_xaxes(showgrid=False)
        fig2.update_yaxes(gridcolor="rgba(255,255,255,0.06)")
        st.plotly_chart(fig2, use_container_width=True)

with right_col:
    # AI Recommendations
    st.markdown('<div class="section-header">🤖 AI Recommendations</div>', unsafe_allow_html=True)
    
    priority_colors = {"Critical": "crimson", "High": "high", "Medium": "medium", "Low": "low"}
    priority_icons = {"Critical": "🔴", "High": "🟠", "Medium": "🟡", "Low": "🟢"}
    
    for rec in recommendations:
        pclass = priority_colors.get(rec["priority"], "low")
        icon = priority_icons.get(rec["priority"], "🟢")
        
        with st.expander(f"{icon} **{rec['title']}** — {rec['priority']}", expanded=rec["priority"]=="Critical"):
            st.markdown(f"""
            <div style="font-size:0.85rem;color:#B8C4D0;line-height:1.6;margin-bottom:8px">
                {rec['description']}
            </div>
            """, unsafe_allow_html=True)
            
            cols = st.columns(2)
            cols[0].markdown(f"**Impact**\n\n{rec['impact']}")
            cols[1].markdown(f"**Confidence**\n\n{rec['confidence']*100:.0f}%")
            
            # Confidence bar
            st.progress(rec["confidence"], text="")
            st.button(f"→ {rec['action']}", key=f"rec_{rec['title'][:20]}", use_container_width=True)
    
    st.markdown("---")
    
    # Status breakdown
    st.markdown('<div class="section-header">Shipment Status Mix</div>', unsafe_allow_html=True)
    
    if not shipments.empty:
        status_counts = shipments["status"].value_counts().reset_index()
        status_counts.columns = ["status", "count"]
        
        colors = {"Delivered": "#00D4AA", "In Transit": "#FFB830", "Delayed": "#FF4757",
                  "Scheduled": "#7B5EA7", "Loading": "#4FC3F7"}
        
        fig3 = go.Figure(go.Pie(
            labels=status_counts["status"],
            values=status_counts["count"],
            hole=0.65,
            marker_colors=[colors.get(s, "#666") for s in status_counts["status"]],
            textinfo="none",
            hovertemplate="%{label}: %{value:,} (%{percent})<extra></extra>",
        ))
        fig3.add_annotation(
            text=f"<b>{len(shipments):,}</b><br><span style='font-size:10px'>TOTAL</span>",
            x=0.5, y=0.5, showarrow=False,
            font=dict(size=16, family="Space Grotesk", color="#E2E8F0"),
        )
        fig3.update_layout(
            plot_bgcolor="rgba(0,0,0,0)",
            paper_bgcolor="rgba(0,0,0,0)",
            showlegend=True,
            legend=dict(orientation="v", x=1, y=0.5, font=dict(size=11, color="#8892A4"), bgcolor="rgba(0,0,0,0)"),
            margin=dict(l=0, r=60, t=0, b=0),
            height=200,
        )
        st.plotly_chart(fig3, use_container_width=True)

st.markdown("---")

# ─── Bottom Row ──────────────────────────────────────────────────────────────────
b1, b2, b3 = st.columns(3)

with b1:
    st.markdown('<div class="section-header">Carrier Performance</div>', unsafe_allow_html=True)
    if not carriers.empty:
        avg_perf = carriers.groupby("carrier_name").agg(
            on_time=("on_time_pct", "mean"),
            cost=("avg_cost_mile", "mean"),
            volume=("volume_shipments", "sum"),
        ).reset_index().sort_values("on_time", ascending=True)
        
        fig4 = go.Figure(go.Bar(
            x=avg_perf["on_time"] * 100,
            y=avg_perf["carrier_name"],
            orientation="h",
            marker=dict(
                color=avg_perf["on_time"] * 100,
                colorscale=[[0, "#FF4757"], [0.5, "#FFB830"], [1, "#00D4AA"]],
                cmin=80, cmax=100,
            ),
            text=[f"{v*100:.1f}%" for v in avg_perf["on_time"]],
            textposition="inside",
            textfont=dict(size=11, color="#0A1628"),
        ))
        fig4.update_layout(
            plot_bgcolor="rgba(0,0,0,0)",
            paper_bgcolor="rgba(0,0,0,0)",
            font=dict(family="Space Grotesk", color="#8892A4", size=11),
            margin=dict(l=0, r=0, t=0, b=0),
            height=250,
            xaxis=dict(showgrid=False, showticklabels=False, range=[75, 100]),
            yaxis=dict(showgrid=False),
        )
        st.plotly_chart(fig4, use_container_width=True)

with b2:
    st.markdown('<div class="section-header">Inventory Risk by Warehouse</div>', unsafe_allow_html=True)
    if not inventory.empty:
        risk_matrix = inventory.groupby(["warehouse_name", "stockout_risk"]).size().unstack(fill_value=0).reset_index()
        
        wh_names = risk_matrix["warehouse_name"].tolist()
        risk_levels = ["Critical", "High", "Medium", "Low"]
        risk_colors = ["#FF4757", "#FFB830", "#7B5EA7", "#00D4AA"]
        
        fig5 = go.Figure()
        for risk, color in zip(risk_levels, risk_colors):
            if risk in risk_matrix.columns:
                fig5.add_trace(go.Bar(
                    name=risk, x=wh_names, y=risk_matrix[risk],
                    marker_color=color,
                ))
        fig5.update_layout(
            plot_bgcolor="rgba(0,0,0,0)",
            paper_bgcolor="rgba(0,0,0,0)",
            font=dict(family="Space Grotesk", color="#8892A4", size=10),
            legend=dict(orientation="h", y=1.05, bgcolor="rgba(0,0,0,0)", font=dict(size=10)),
            margin=dict(l=0, r=0, t=20, b=0),
            height=250,
            barmode="stack",
            xaxis=dict(showgrid=False, tickangle=-15),
            yaxis=dict(showgrid=False),
        )
        st.plotly_chart(fig5, use_container_width=True)

with b3:
    st.markdown('<div class="section-header">Carbon Emissions Tracking</div>', unsafe_allow_html=True)
    if not emissions.empty:
        daily_em = emissions.copy()
        daily_em["date"] = pd.to_datetime(daily_em["planned_departure"]).dt.date
        daily_em_agg = daily_em.groupby("date").agg(
            actual_co2=("co2_kg", "sum"),
            optimized_co2=("co2_optimized", "sum"),
        ).reset_index()
        
        fig6 = go.Figure()
        fig6.add_trace(go.Scatter(
            x=daily_em_agg["date"], y=daily_em_agg["actual_co2"] / 1000,
            name="Actual CO₂ (t)", fill="tozeroy",
            fillcolor="rgba(255,71,87,0.1)", line=dict(color="#FF4757", width=2),
        ))
        fig6.add_trace(go.Scatter(
            x=daily_em_agg["date"], y=daily_em_agg["optimized_co2"] / 1000,
            name="Optimized CO₂ (t)", fill="tozeroy",
            fillcolor="rgba(0,212,170,0.1)", line=dict(color="#00D4AA", width=2, dash="dot"),
        ))
        fig6.update_layout(
            plot_bgcolor="rgba(0,0,0,0)",
            paper_bgcolor="rgba(0,0,0,0)",
            font=dict(family="Space Grotesk", color="#8892A4", size=11),
            legend=dict(orientation="h", y=1.05, bgcolor="rgba(0,0,0,0)", font=dict(size=10)),
            margin=dict(l=0, r=0, t=20, b=0),
            height=250,
            hovermode="x unified",
            xaxis=dict(showgrid=False),
            yaxis=dict(showgrid=False, title="CO₂ Tonnes"),
        )
        st.plotly_chart(fig6, use_container_width=True)

# ─── Auto-refresh ────────────────────────────────────────────────────────────────
if auto_refresh:
    time.sleep(30)
    st.rerun()
