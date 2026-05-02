"""
Page 2 — Real-Time Operations
Live shipment tracking, delay alerts, dispatch control
"""
import streamlit as st
import pandas as pd
import numpy as np
import plotly.express as px
import plotly.graph_objects as go
from datetime import datetime, timedelta

st.set_page_config(page_title="Real-Time Ops · LogistiQ", page_icon="📡", layout="wide")

# Shared CSS
st.markdown("""
<style>
@import url('https://fonts.googleapis.com/css2?family=Space+Grotesk:wght@300;400;500;600;700&family=JetBrains+Mono:wght@400;600&display=swap');
html, body, [class*="css"], .stApp { font-family: 'Space Grotesk', sans-serif !important; background: #0A1628 !important; color: #E2E8F0 !important; }
[data-testid="stSidebar"] { background: #112240 !important; border-right: 1px solid rgba(0,212,170,0.15) !important; }
[data-testid="stSidebar"] * { color: #E2E8F0 !important; }
[data-testid="metric-container"] { background: rgba(17,34,64,0.9) !important; border: 1px solid rgba(0,212,170,0.15) !important; border-radius: 12px !important; padding: 16px !important; }
[data-testid="stMetricValue"] { font-size: 1.8rem !important; font-weight: 700 !important; color: #00D4AA !important; }
[data-testid="stMetricLabel"] { font-size: 0.75rem !important; color: #8892A4 !important; text-transform: uppercase !important; letter-spacing: 0.08em !important; }
.stButton > button { background: linear-gradient(135deg, #00D4AA, #00A88A) !important; color: #0A1628 !important; font-weight: 700 !important; border: none !important; border-radius: 8px !important; }
h1, h2, h3 { color: #E2E8F0 !important; }
.section-header { font-size: 0.7rem; font-weight: 600; letter-spacing: 0.12em; text-transform: uppercase; color: #00D4AA; margin-bottom: 12px; padding-bottom: 8px; border-bottom: 1px solid rgba(0,212,170,0.15); }
[data-baseweb="tab-list"] { background: #112240 !important; border-radius: 10px !important; padding: 4px !important; }
[data-baseweb="tab"] { background: transparent !important; color: #8892A4 !important; border-radius: 8px !important; font-weight: 500 !important; }
[aria-selected="true"][data-baseweb="tab"] { background: #00D4AA !important; color: #0A1628 !important; }
</style>
""", unsafe_allow_html=True)

st.markdown("# 📡 Real-Time Operations")
st.markdown("<p style='color:#8892A4;margin-top:-8px'>Live shipment tracking · Delay intelligence · Dispatch management</p>", unsafe_allow_html=True)

@st.cache_data(ttl=60, show_spinner=False)
def load_ops_data(start_str, end_str):
    from simulation import generate_shipments, get_seed
    seed = get_seed(f"{start_str}:{end_str}")
    start = datetime.fromisoformat(start_str)
    end = datetime.fromisoformat(end_str)
    return generate_shipments(start, end, seed)

start_d = (datetime.now() - timedelta(days=30)).date()
end_d = datetime.now().date()
shipments = load_ops_data(str(start_d), str(end_d))

# ─── KPIs ────────────────────────────────────────────────────────────────────────
in_transit = shipments[shipments["status"] == "In Transit"]
delayed = shipments[shipments["delay_hours"] > 2]
on_time = shipments[(shipments["status"] == "Delivered") & (shipments["on_time"] == True)]

k1, k2, k3, k4, k5 = st.columns(5)
k1.metric("In Transit", f"{len(in_transit):,}", "Active right now")
k2.metric("Delayed", f"{len(delayed):,}", f"{len(delayed)/max(len(shipments),1)*100:.1f}% of total")
k3.metric("Avg Delay", f"{shipments['delay_hours'].mean():.1f}h", "When delayed")
k4.metric("Weather Impacted", f"{shipments['weather_impacted'].sum():,}")
k5.metric("Freight Cost (Period)", f"${shipments['cost_usd'].sum():,.0f}")

st.markdown("---")

# ─── Live Map ─────────────────────────────────────────────────────────────────────
tab1, tab2, tab3 = st.tabs(["🗺️ Live Map", "📊 Gantt Timeline", "⚠️ Delay Intelligence"])

with tab1:
    st.markdown('<div class="section-header">Active Shipment Map</div>', unsafe_allow_html=True)
    
    col1, col2 = st.columns([3, 1])
    
    with col1:
        # Create map with plotly
        fig_map = go.Figure()
        
        status_config = {
            "In Transit": {"color": "#FFB830", "size": 10, "symbol": "circle"},
            "Delayed":    {"color": "#FF4757", "size": 12, "symbol": "x"},
            "Delivered":  {"color": "#00D4AA", "size": 7,  "symbol": "circle"},
            "Scheduled":  {"color": "#7B5EA7", "size": 7,  "symbol": "circle"},
            "Loading":    {"color": "#4FC3F7", "size": 8,  "symbol": "circle"},
        }
        
        for status, cfg in status_config.items():
            mask = shipments["status"] == status
            df_s = shipments[mask]
            if not df_s.empty:
                fig_map.add_trace(go.Scattergeo(
                    lat=df_s["cur_lat"],
                    lon=df_s["cur_lon"],
                    mode="markers",
                    name=status,
                    marker=dict(size=cfg["size"], color=cfg["color"], opacity=0.85,
                                line=dict(width=0.5, color="white")),
                    text=df_s["shipment_id"] + "<br>" + df_s["carrier_name"] + 
                         "<br>Delay: " + df_s["delay_hours"].astype(str) + "h",
                    hovertemplate="%{text}<extra></extra>",
                ))
        
        # Origin-destination lines for in-transit
        sample_transit = in_transit.head(30)
        for _, row in sample_transit.iterrows():
            fig_map.add_trace(go.Scattergeo(
                lat=[row["origin_lat"], row["cur_lat"], row["dest_lat"]],
                lon=[row["origin_lon"], row["cur_lon"], row["dest_lon"]],
                mode="lines",
                line=dict(width=1, color="rgba(255,184,48,0.25)"),
                showlegend=False,
                hoverinfo="skip",
            ))
        
        # Warehouse markers
        from simulation import WAREHOUSE_DATA
        wh_df = pd.DataFrame(WAREHOUSE_DATA)
        fig_map.add_trace(go.Scattergeo(
            lat=wh_df["lat"], lon=wh_df["lon"],
            mode="markers+text",
            name="Warehouses",
            marker=dict(size=16, color="#00D4AA", symbol="square",
                        line=dict(width=2, color="#0A1628")),
            text=wh_df["name"],
            textposition="top right",
            textfont=dict(size=9, color="#00D4AA"),
            hovertemplate="%{text}<extra></extra>",
        ))
        
        fig_map.update_layout(
            geo=dict(
                scope="usa",
                bgcolor="rgba(10,22,40,0.0)",
                showland=True, landcolor="#112240",
                showcoastlines=True, coastlinecolor="rgba(0,212,170,0.3)",
                showstates=True, statecolor="rgba(0,212,170,0.1)",
                showcountries=True, countrycolor="rgba(0,212,170,0.3)",
                projection_type="albers usa",
            ),
            paper_bgcolor="rgba(0,0,0,0)",
            plot_bgcolor="rgba(0,0,0,0)",
            legend=dict(orientation="h", y=-0.05, bgcolor="rgba(0,0,0,0)",
                        font=dict(color="#8892A4", size=11)),
            margin=dict(l=0, r=0, t=0, b=0),
            height=500,
            font=dict(family="Space Grotesk", color="#8892A4"),
        )
        st.plotly_chart(fig_map, use_container_width=True)
    
    with col2:
        st.markdown('<div class="section-header">Active Alerts</div>', unsafe_allow_html=True)
        
        top_delayed = shipments[shipments["delay_hours"] > 2].nlargest(8, "delay_hours")
        for _, row in top_delayed.iterrows():
            severity = "🔴" if row["delay_hours"] > 6 else "🟠"
            st.markdown(f"""
            <div style="background:rgba(17,34,64,0.9);border-left:3px solid {'#FF4757' if row['delay_hours']>6 else '#FFB830'};
                        border-radius:0 8px 8px 0;padding:10px 12px;margin-bottom:8px">
                <div style="font-size:0.7rem;font-weight:700;color:#E2E8F0">{severity} {row['shipment_id']}</div>
                <div style="font-size:0.65rem;color:#8892A4">{row['carrier_name']}</div>
                <div style="font-size:0.7rem;color:#FF4757;font-weight:600">{row['delay_hours']:.1f}h delay</div>
                <div style="font-size:0.6rem;color:#8892A4">{row['origin_name']} → {row['dest_name']}</div>
            </div>
            """, unsafe_allow_html=True)

with tab2:
    st.markdown('<div class="section-header">Shipment Timeline (Last 7 Days)</div>', unsafe_allow_html=True)
    
    recent = shipments[shipments["planned_departure"] >= pd.Timestamp(datetime.now() - timedelta(days=7))]
    gantt_sample = recent.nlargest(40, "delay_hours") if len(recent) > 40 else recent
    
    if not gantt_sample.empty:
        gantt_sample = gantt_sample.copy()
        gantt_sample["Task"] = gantt_sample["shipment_id"]
        gantt_sample["Start"] = gantt_sample["planned_departure"]
        gantt_sample["Finish"] = gantt_sample["planned_arrival"]
        gantt_sample["Color"] = gantt_sample["delay_hours"].apply(
            lambda x: "#FF4757" if x > 4 else "#FFB830" if x > 1 else "#00D4AA"
        )
        
        fig_gantt = go.Figure()
        for _, row in gantt_sample.iterrows():
            fig_gantt.add_trace(go.Scatter(
                x=[row["Start"], row["Finish"]],
                y=[row["Task"], row["Task"]],
                mode="lines",
                line=dict(width=8, color=row["Color"]),
                hovertemplate=f"{row['Task']}<br>{row['carrier_name']}<br>Delay: {row['delay_hours']:.1f}h<extra></extra>",
                showlegend=False,
            ))
        
        fig_gantt.update_layout(
            paper_bgcolor="rgba(0,0,0,0)",
            plot_bgcolor="rgba(0,0,0,0)",
            font=dict(family="Space Grotesk", color="#8892A4", size=9),
            margin=dict(l=0, r=0, t=0, b=0),
            height=500,
            xaxis=dict(showgrid=True, gridcolor="rgba(255,255,255,0.05)"),
            yaxis=dict(showgrid=False, tickfont=dict(size=8)),
            hovermode="y unified",
        )
        st.plotly_chart(fig_gantt, use_container_width=True)

with tab3:
    st.markdown('<div class="section-header">Delay Pattern Analysis</div>', unsafe_allow_html=True)
    
    c1, c2 = st.columns(2)
    
    with c1:
        # Delay by carrier
        delay_carrier = shipments.groupby("carrier_name")["delay_hours"].agg(["mean", "max", "count"]).reset_index()
        delay_carrier.columns = ["carrier", "avg_delay", "max_delay", "shipments"]
        delay_carrier = delay_carrier.sort_values("avg_delay", ascending=False)
        
        fig_dc = px.bar(delay_carrier, x="carrier", y="avg_delay",
                        color="avg_delay",
                        color_continuous_scale=[[0, "#00D4AA"], [0.5, "#FFB830"], [1, "#FF4757"]],
                        title="Avg Delay by Carrier (hours)",
                        text=delay_carrier["avg_delay"].apply(lambda x: f"{x:.1f}h"))
        fig_dc.update_layout(
            paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="rgba(0,0,0,0)",
            font=dict(family="Space Grotesk", color="#8892A4"),
            title_font=dict(size=13), margin=dict(l=0, r=0, t=40, b=0),
            height=280, showlegend=False, coloraxis_showscale=False,
            xaxis=dict(showgrid=False, tickangle=-30, tickfont=dict(size=10)),
            yaxis=dict(showgrid=False),
        )
        fig_dc.update_traces(textposition="outside", textfont=dict(color="#E2E8F0", size=10))
        st.plotly_chart(fig_dc, use_container_width=True)
    
    with c2:
        # Delay heatmap by region
        delay_reg = shipments.groupby(["region", shipments["planned_departure"].dt.day_name()])["delay_hours"].mean().reset_index()
        delay_reg.columns = ["region", "day", "avg_delay"]
        day_order = ["Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday", "Sunday"]
        delay_reg["day"] = pd.Categorical(delay_reg["day"], categories=day_order, ordered=True)
        delay_pivot = delay_reg.pivot_table(values="avg_delay", index="region", columns="day", aggfunc="mean")
        
        if not delay_pivot.empty:
            fig_heat = px.imshow(delay_pivot, 
                                 color_continuous_scale=[[0, "#00D4AA"], [0.5, "#FFB830"], [1, "#FF4757"]],
                                 title="Delay Heatmap: Region × Day of Week",
                                 aspect="auto")
            fig_heat.update_layout(
                paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="rgba(0,0,0,0)",
                font=dict(family="Space Grotesk", color="#8892A4"),
                title_font=dict(size=13), margin=dict(l=0, r=0, t=40, b=0),
                height=280,
            )
            st.plotly_chart(fig_heat, use_container_width=True)

# ─── Dispatch Panel ───────────────────────────────────────────────────────────────
st.markdown("---")
st.markdown('<div class="section-header">Dispatch Control Panel</div>', unsafe_allow_html=True)

d1, d2 = st.columns([2, 1])

with d1:
    if not in_transit.empty:
        display_df = in_transit[["shipment_id", "carrier_name", "origin_name", "dest_name",
                                   "delay_hours", "weight_kg", "cost_usd", "weather_impacted"]].head(15)
        display_df.columns = ["ID", "Carrier", "Origin", "Destination", "Delay (h)", "Weight (kg)", "Cost ($)", "Weather"]
        display_df["Delay (h)"] = display_df["Delay (h)"].round(1)
        display_df["Weight (kg)"] = display_df["Weight (kg)"].round(0).astype(int)
        display_df["Cost ($)"] = display_df["Cost ($)"].round(0).astype(int)
        st.dataframe(display_df, use_container_width=True, height=350,
                     column_config={"Delay (h)": st.column_config.NumberColumn(format="%.1f"),
                                    "Weather": st.column_config.CheckboxColumn()})

with d2:
    st.markdown("**Quick Actions**")
    if st.button("🔁 Reroute Delayed Shipments", use_container_width=True):
        st.success(f"✅ Rerouting {len(delayed)} delayed shipments via alternate corridors")
    if st.button("📞 Alert Affected Customers", use_container_width=True):
        st.info("📧 Customer notifications queued for dispatch")
    if st.button("🚛 Dispatch Emergency Fleet", use_container_width=True):
        st.warning("⚡ Emergency dispatch protocol initiated")
    if st.button("📊 Generate Delay Report", use_container_width=True):
        st.success("📋 Report ready for download")
    
    st.markdown("---")
    st.markdown("**Real-time Feed**")
    for i, (_, row) in enumerate(shipments.nlargest(6, "delay_hours").iterrows()):
        ts = datetime.now() - timedelta(minutes=i*3 + np.random.randint(0,5))
        st.markdown(f"""
        <div style="font-size:0.68rem;padding:4px 0;border-bottom:1px solid rgba(0,212,170,0.08);color:#8892A4">
            <span style="color:#7B5EA7">{ts.strftime('%H:%M')}</span> · 
            {row['shipment_id']} delayed {row['delay_hours']:.0f}h
        </div>
        """, unsafe_allow_html=True)
