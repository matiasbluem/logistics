"""
Page 5 — Analytics
Deep-dive metrics, carrier scorecard, bottleneck identification
"""
import streamlit as st
import pandas as pd
import numpy as np
import plotly.express as px
import plotly.graph_objects as go
from plotly.subplots import make_subplots
from datetime import datetime, timedelta

st.set_page_config(page_title="Analytics · LogistiQ", page_icon="📊", layout="wide")

st.markdown("""
<style>
@import url('https://fonts.googleapis.com/css2?family=Space+Grotesk:wght@300;400;500;600;700&display=swap');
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

st.markdown("# 📊 Analytics")
st.markdown("<p style='color:#8892A4;margin-top:-8px'>Deep-dive metrics · Carrier scorecards · Performance trends · Bottleneck analysis</p>", unsafe_allow_html=True)

@st.cache_data(ttl=300, show_spinner=False)
def load_data():
    from simulation import generate_shipments, generate_carrier_performance, generate_orders, get_seed
    start = datetime.now() - timedelta(days=30)
    end = datetime.now()
    seed = get_seed(f"{start.date()}:{end.date()}")
    return {
        "shipments": generate_shipments(start, end, seed),
        "carriers": generate_carrier_performance(start, end, seed),
        "orders": generate_orders(start, end, seed),
    }

data = load_data()
shipments = data["shipments"]
carriers = data["carriers"]
orders = data["orders"]

tab1, tab2, tab3, tab4 = st.tabs(["📈 Trends", "🚛 Carrier Scorecard", "🔍 Bottlenecks", "💰 Cost Analysis"])

with tab1:
    st.markdown('<div class="section-header">Time-Series Trend Analysis</div>', unsafe_allow_html=True)
    
    metric = st.selectbox("Select Metric", 
                          ["Shipment Volume", "On-Time Rate", "Average Delay", "Freight Cost", "Order Volume"])
    
    granularity = st.radio("Granularity", ["Daily", "Weekly"], horizontal=True)
    freq = "D" if granularity == "Daily" else "W"
    
    shipments_copy = shipments.copy()
    shipments_copy["period"] = shipments_copy["planned_departure"].dt.to_period(freq).dt.to_timestamp()
    orders_copy = orders.copy()
    orders_copy["period"] = orders_copy["order_date"].dt.to_period(freq).dt.to_timestamp()
    
    if metric == "Shipment Volume":
        ts = shipments_copy.groupby("period").size().reset_index(name="value")
        label = "Shipments"
        color = "#00D4AA"
    elif metric == "On-Time Rate":
        ts = shipments_copy.groupby("period")["on_time"].mean().reset_index(name="value")
        ts["value"] = ts["value"] * 100
        label = "On-Time %"
        color = "#7B5EA7"
    elif metric == "Average Delay":
        ts = shipments_copy.groupby("period")["delay_hours"].mean().reset_index(name="value")
        label = "Avg Delay (h)"
        color = "#FFB830"
    elif metric == "Freight Cost":
        ts = shipments_copy.groupby("period")["cost_usd"].sum().reset_index(name="value")
        label = "Freight Cost ($)"
        color = "#FF4757"
    else:
        ts = orders_copy.groupby("period").size().reset_index(name="value")
        label = "Orders"
        color = "#4FC3F7"
    
    if not ts.empty:
        # Rolling average
        ts["rolling_avg"] = ts["value"].rolling(window=7, min_periods=1).mean()
        
        fig = go.Figure()
        fig.add_trace(go.Scatter(
            x=ts["period"], y=ts["value"],
            name=label, fill="tozeroy",
            fillcolor=f"rgba({','.join(str(int(int(color[i:i+2],16))) for i in (1,3,5))},0.1)",
            line=dict(color=color, width=2),
            mode="lines+markers", marker=dict(size=4),
        ))
        fig.add_trace(go.Scatter(
            x=ts["period"], y=ts["rolling_avg"],
            name="7-day Avg", line=dict(color="white", width=1.5, dash="dot"),
        ))
        
        # Trend line
        x_num = np.arange(len(ts))
        if len(x_num) > 1:
            z = np.polyfit(x_num, ts["value"].fillna(0), 1)
            trend = np.poly1d(z)(x_num)
            trend_color = "#00D4AA" if z[0] > 0 else "#FF4757"
            fig.add_trace(go.Scatter(
                x=ts["period"], y=trend,
                name=f"Trend ({'↑' if z[0]>0 else '↓'})",
                line=dict(color=trend_color, width=1.5, dash="dash"),
            ))
        
        fig.update_layout(
            paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="rgba(0,0,0,0)",
            font=dict(family="Space Grotesk", color="#8892A4"),
            legend=dict(orientation="h", y=1.05, bgcolor="rgba(0,0,0,0)", font=dict(size=11)),
            margin=dict(l=0, r=0, t=20, b=0), height=350,
            hovermode="x unified",
            xaxis=dict(showgrid=False),
            yaxis=dict(showgrid=True, gridcolor="rgba(255,255,255,0.05)"),
        )
        st.plotly_chart(fig, use_container_width=True)
        
        # Stats row
        s1, s2, s3, s4 = st.columns(4)
        s1.metric("Period Average", f"{ts['value'].mean():.1f}")
        s2.metric("Peak Value", f"{ts['value'].max():.1f}")
        s3.metric("Min Value", f"{ts['value'].min():.1f}")
        change = (ts["value"].iloc[-1] - ts["value"].iloc[0]) / max(abs(ts["value"].iloc[0]), 0.01) * 100
        s4.metric("Period Change", f"{change:+.1f}%", delta_color="normal" if change > 0 else "inverse")

with tab2:
    st.markdown('<div class="section-header">Carrier Performance Scorecard</div>', unsafe_allow_html=True)
    
    from simulation import CARRIER_DATA
    
    # Aggregate carrier stats
    carrier_agg = carriers.groupby("carrier_name").agg(
        on_time=("on_time_pct", "mean"),
        avg_cost=("avg_cost_mile", "mean"),
        volume=("volume_shipments", "sum"),
        damage=("damage_rate", "mean"),
        utilization=("capacity_utilization", "mean"),
        satisfaction=("customer_satisfaction", "mean"),
    ).reset_index()
    
    # Compute overall score
    carrier_agg["cost_score"] = 1 - (carrier_agg["avg_cost"] - carrier_agg["avg_cost"].min()) / \
                                     (carrier_agg["avg_cost"].max() - carrier_agg["avg_cost"].min())
    carrier_agg["overall_score"] = (
        carrier_agg["on_time"] * 0.4 +
        carrier_agg["cost_score"] * 0.25 +
        (1 - carrier_agg["damage"]) * 0.2 +
        carrier_agg["satisfaction"] / 5 * 0.15
    ) * 100
    
    # Radar chart for top 4 carriers
    categories = ["On-Time %", "Cost Efficiency", "Low Damage", "Utilization", "Satisfaction"]
    
    fig_radar = go.Figure()
    colors_r = ["#00D4AA", "#FFB830", "#FF4757", "#7B5EA7"]
    
    for i, (_, row) in enumerate(carrier_agg.head(4).iterrows()):
        values = [
            row["on_time"] * 100,
            row["cost_score"] * 100,
            (1 - row["damage"]) * 100,
            row["utilization"] * 100,
            row["satisfaction"] / 5 * 100,
        ]
        values.append(values[0])  # Close polygon
        
        fig_radar.add_trace(go.Scatterpolar(
            r=values, theta=categories + [categories[0]],
            fill="toself", fillcolor=f"rgba({','.join(str(int(int(colors_r[i][j:j+2],16))) for j in (1,3,5))},0.1)",
            line=dict(color=colors_r[i], width=2),
            name=row["carrier_name"],
        ))
    
    fig_radar.update_layout(
        polar=dict(
            bgcolor="rgba(17,34,64,0.5)",
            radialaxis=dict(range=[0, 100], showticklabels=True, tickfont=dict(size=9, color="#8892A4"), gridcolor="rgba(255,255,255,0.1)"),
            angularaxis=dict(tickfont=dict(size=11, color="#E2E8F0"), gridcolor="rgba(255,255,255,0.1)"),
        ),
        paper_bgcolor="rgba(0,0,0,0)",
        font=dict(family="Space Grotesk", color="#8892A4"),
        legend=dict(orientation="h", y=-0.15, bgcolor="rgba(0,0,0,0)", font=dict(size=11)),
        margin=dict(l=40, r=40, t=20, b=60),
        height=400,
    )
    
    c1, c2 = st.columns([2, 1])
    with c1:
        st.plotly_chart(fig_radar, use_container_width=True)
    
    with c2:
        st.markdown("**Overall Carrier Rankings**")
        ranked = carrier_agg.sort_values("overall_score", ascending=False).reset_index(drop=True)
        for i, row in ranked.iterrows():
            medal = ["🥇", "🥈", "🥉", "4️⃣", "5️⃣", "6️⃣", "7️⃣", "8️⃣"][i]
            score_color = "#00D4AA" if row["overall_score"] >= 85 else "#FFB830" if row["overall_score"] >= 75 else "#FF4757"
            st.markdown(f"""
            <div style="background:rgba(17,34,64,0.9);border-radius:8px;padding:10px 14px;margin-bottom:8px;
                        border-left:3px solid {score_color}">
                <div style="font-size:0.85rem;font-weight:600;color:#E2E8F0">{medal} {row['carrier_name']}</div>
                <div style="font-size:0.75rem;color:#8892A4">Score: <span style="color:{score_color};font-weight:700">{row['overall_score']:.1f}</span> · OTP: {row['on_time']*100:.1f}%</div>
            </div>
            """, unsafe_allow_html=True)
    
    # Detailed table
    st.markdown('<div class="section-header" style="margin-top:8px">Detailed Scorecard</div>', unsafe_allow_html=True)
    sc_display = ranked[["carrier_name", "on_time", "avg_cost", "damage", "utilization", "satisfaction", "overall_score", "volume"]].copy()
    sc_display.columns = ["Carrier", "OTP", "Cost/Mile", "Damage Rate", "Utilization", "CSAT", "Score", "Volume"]
    sc_display["OTP"] = (sc_display["OTP"] * 100).round(1)
    sc_display["Cost/Mile"] = sc_display["Cost/Mile"].round(2)
    sc_display["Damage Rate"] = (sc_display["Damage Rate"] * 100).round(2)
    sc_display["Utilization"] = (sc_display["Utilization"] * 100).round(1)
    sc_display["CSAT"] = sc_display["CSAT"].round(2)
    sc_display["Score"] = sc_display["Score"].round(1)
    st.dataframe(sc_display, use_container_width=True,
                 column_config={
                     "OTP": st.column_config.ProgressColumn(min_value=0, max_value=100, format="%.1f%%"),
                     "Score": st.column_config.ProgressColumn(min_value=0, max_value=100, format="%.1f"),
                 })

with tab3:
    st.markdown('<div class="section-header">Supply Chain Bottleneck Identification</div>', unsafe_allow_html=True)
    
    c1, c2 = st.columns(2)
    
    with c1:
        # Delay distribution
        fig_dist = px.histogram(
            shipments[shipments["delay_hours"] > 0],
            x="delay_hours", nbins=30, color="carrier_name",
            barmode="overlay", opacity=0.7,
            title="Delay Distribution by Carrier",
            labels={"delay_hours": "Delay Hours"},
        )
        fig_dist.update_layout(
            paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="rgba(0,0,0,0)",
            font=dict(family="Space Grotesk", color="#8892A4"),
            margin=dict(l=0, r=0, t=40, b=0), height=300,
            legend=dict(orientation="h", y=1.05, bgcolor="rgba(0,0,0,0)", font=dict(size=9)),
            xaxis=dict(showgrid=False),
            yaxis=dict(showgrid=False),
        )
        st.plotly_chart(fig_dist, use_container_width=True)
    
    with c2:
        # Route performance (origin → dest pairs)
        route_perf = shipments.groupby(["origin_name", "dest_name"]).agg(
            count=("shipment_id", "count"),
            avg_delay=("delay_hours", "mean"),
            avg_cost=("cost_usd", "mean"),
        ).reset_index().nlargest(15, "avg_delay")
        
        route_perf["route"] = route_perf["origin_name"].str.split().str[0] + "→" + route_perf["dest_name"].str.split().str[0]
        
        fig_route = px.bar(
            route_perf, x="avg_delay", y="route", orientation="h",
            color="avg_delay",
            color_continuous_scale=[[0, "#00D4AA"], [0.5, "#FFB830"], [1, "#FF4757"]],
            title="Top Routes by Average Delay",
            text=route_perf["avg_delay"].apply(lambda x: f"{x:.1f}h"),
        )
        fig_route.update_layout(
            paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="rgba(0,0,0,0)",
            font=dict(family="Space Grotesk", color="#8892A4"),
            margin=dict(l=0, r=0, t=40, b=0), height=300,
            showlegend=False, coloraxis_showscale=False,
            xaxis=dict(showgrid=False, showticklabels=False),
            yaxis=dict(showgrid=False, tickfont=dict(size=9)),
        )
        fig_route.update_traces(textposition="outside", textfont=dict(color="#E2E8F0", size=10))
        st.plotly_chart(fig_route, use_container_width=True)
    
    # Sankey-style flow showing delay sources
    st.markdown('<div class="section-header">Delay Root Cause Analysis</div>', unsafe_allow_html=True)
    
    delay_causes = {
        "Carrier Performance": shipments[(shipments["delay_hours"] > 2) & (~shipments["weather_impacted"])]["delay_hours"].sum(),
        "Weather Impact": shipments[shipments["weather_impacted"]]["delay_hours"].sum(),
        "Loading/Unloading": shipments["delay_hours"].sum() * 0.12,
        "Traffic/Road": shipments["delay_hours"].sum() * 0.08,
        "Documentation": shipments["delay_hours"].sum() * 0.05,
    }
    
    fig_causes = go.Figure(go.Waterfall(
        name="Delay Hours",
        orientation="v",
        x=list(delay_causes.keys()),
        y=list(delay_causes.values()),
        connector=dict(line=dict(color="rgba(0,212,170,0.3)", width=1)),
        increasing=dict(marker=dict(color="#FF4757")),
        decreasing=dict(marker=dict(color="#00D4AA")),
        text=[f"{v:,.0f}h" for v in delay_causes.values()],
        textposition="outside",
    ))
    fig_causes.update_layout(
        paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="rgba(0,0,0,0)",
        font=dict(family="Space Grotesk", color="#8892A4"),
        margin=dict(l=0, r=0, t=20, b=0), height=300,
        xaxis=dict(showgrid=False),
        yaxis=dict(showgrid=False, title="Delay Hours"),
    )
    st.plotly_chart(fig_causes, use_container_width=True)

with tab4:
    st.markdown('<div class="section-header">Cost Analysis</div>', unsafe_allow_html=True)
    
    c1, c2 = st.columns(2)
    
    with c1:
        # Cost per km scatter
        fig_scatter = px.scatter(
            shipments, x="distance_km", y="cost_usd",
            color="carrier_name", size="weight_kg",
            opacity=0.6, size_max=15,
            title="Cost vs. Distance by Carrier",
            labels={"distance_km": "Distance (km)", "cost_usd": "Cost ($)"},
            hover_data=["shipment_id", "delay_hours"],
        )
        fig_scatter.update_layout(
            paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="rgba(0,0,0,0)",
            font=dict(family="Space Grotesk", color="#8892A4"),
            legend=dict(orientation="h", y=1.05, bgcolor="rgba(0,0,0,0)", font=dict(size=9)),
            margin=dict(l=0, r=0, t=40, b=0), height=350,
            xaxis=dict(showgrid=True, gridcolor="rgba(255,255,255,0.05)"),
            yaxis=dict(showgrid=True, gridcolor="rgba(255,255,255,0.05)"),
        )
        st.plotly_chart(fig_scatter, use_container_width=True)
    
    with c2:
        # Cost trend by week
        s_copy = shipments.copy()
        s_copy["week"] = s_copy["planned_departure"].dt.to_period("W").dt.to_timestamp()
        cost_wk = s_copy.groupby(["week", "carrier_name"])["cost_usd"].sum().reset_index()
        
        fig_cost = px.area(cost_wk, x="week", y="cost_usd", color="carrier_name",
                            title="Weekly Freight Cost by Carrier",
                            labels={"cost_usd": "Cost ($)", "week": "Week"},
                            color_discrete_sequence=["#00D4AA","#FFB830","#FF4757","#7B5EA7","#4FC3F7","#A8E6CF","#FF8C94","#98D8C8"])
        fig_cost.update_layout(
            paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="rgba(0,0,0,0)",
            font=dict(family="Space Grotesk", color="#8892A4"),
            legend=dict(orientation="h", y=1.05, bgcolor="rgba(0,0,0,0)", font=dict(size=9)),
            margin=dict(l=0, r=0, t=40, b=0), height=350,
            xaxis=dict(showgrid=False),
            yaxis=dict(showgrid=False, tickprefix="$"),
        )
        st.plotly_chart(fig_cost, use_container_width=True)
    
    # Cost breakdown summary
    st.markdown('<div class="section-header">Period Cost Summary</div>', unsafe_allow_html=True)
    
    by_carrier = shipments.groupby("carrier_name").agg(
        total_cost=("cost_usd", "sum"),
        avg_cost=("cost_usd", "mean"),
        shipments=("shipment_id", "count"),
        cost_per_km=("cost_usd", lambda x: (x / shipments.loc[x.index, "distance_km"]).mean()),
    ).reset_index().sort_values("total_cost", ascending=False)
    
    by_carrier.columns = ["Carrier", "Total Cost ($)", "Avg Cost ($)", "Shipments", "$/km"]
    by_carrier["Total Cost ($)"] = by_carrier["Total Cost ($)"].round(0)
    by_carrier["Avg Cost ($)"] = by_carrier["Avg Cost ($)"].round(0)
    by_carrier["$/km"] = by_carrier["$/km"].round(3)
    
    st.dataframe(by_carrier, use_container_width=True,
                 column_config={
                     "Total Cost ($)": st.column_config.NumberColumn(format="$%.0f"),
                     "Avg Cost ($)": st.column_config.NumberColumn(format="$%.0f"),
                 })
