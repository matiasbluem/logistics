"""
Page 4 — Route Planning
Route optimizer, load balancing, cost/service tradeoffs
"""
import streamlit as st
import pandas as pd
import numpy as np
import plotly.graph_objects as go
import plotly.express as px
from datetime import datetime, timedelta

st.set_page_config(page_title="Route Planning · LogistiQ", page_icon="🗺️", layout="wide")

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

st.markdown("# 🗺️ Route Planning & Optimization")
st.markdown("<p style='color:#8892A4;margin-top:-8px'>AI-powered routing · Load balancing · Carrier allocation · Backhaul opportunities</p>", unsafe_allow_html=True)

from simulation import WAREHOUSE_DATA, CARRIER_DATA

# ─── Route optimization parameters ───────────────────────────────────────────────
with st.sidebar:
    st.markdown("**Optimization Parameters**")
    cost_weight = st.slider("Cost Priority", 0.0, 1.0, 0.40, 0.05)
    service_weight = st.slider("Service Priority", 0.0, 1.0, 0.40, 0.05)
    carbon_weight = 1.0 - cost_weight - service_weight
    st.info(f"Carbon Priority: {carbon_weight:.2f}")
    
    st.markdown("---")
    max_stops = st.slider("Max Stops per Route", 1, 8, 4)
    max_km = st.slider("Max Route Distance (km)", 500, 3000, 1500)
    time_window = st.slider("Delivery Window (hours)", 12, 72, 24)
    
    if st.button("🔄 Re-optimize Routes", use_container_width=True):
        st.session_state["routes_optimized"] = True
        st.success("Routes optimized!")

tab1, tab2, tab3 = st.tabs(["🗺️ Route Optimizer", "⚖️ Load Balancing", "💚 Backhaul Finder"])

with tab1:
    st.markdown('<div class="section-header">Interactive Route Optimizer</div>', unsafe_allow_html=True)
    
    # Generate some routes
    np.random.seed(42)
    
    wh_df = pd.DataFrame(WAREHOUSE_DATA)
    
    # Create simulated optimized routes
    routes = []
    for route_num in range(5):
        np.random.seed(route_num * 13)
        origin = WAREHOUSE_DATA[route_num % len(WAREHOUSE_DATA)]
        waypoints = []
        total_km = 0
        
        # Add intermediate points
        n_stops = np.random.randint(2, max_stops + 1)
        for i in range(n_stops):
            lat = origin["lat"] + np.random.uniform(-8, 8)
            lon = origin["lon"] + np.random.uniform(-12, 12)
            lat = max(25, min(48, lat))
            lon = max(-125, min(-68, lon))
            waypoints.append({"lat": lat, "lon": lon, "stop": i + 1})
        
        dest = WAREHOUSE_DATA[(route_num + 2) % len(WAREHOUSE_DATA)]
        waypoints.append({"lat": dest["lat"], "lon": dest["lon"], "stop": n_stops + 1})
        
        # Compute metrics
        all_lats = [origin["lat"]] + [w["lat"] for w in waypoints]
        all_lons = [origin["lon"]] + [w["lon"] for w in waypoints]
        for i in range(len(all_lats) - 1):
            seg_km = np.sqrt((all_lats[i+1]-all_lats[i])**2 * 111**2 + 
                             (all_lons[i+1]-all_lons[i])**2 * 85**2)
            total_km += seg_km
        
        carrier = CARRIER_DATA[route_num % len(CARRIER_DATA)]
        base_cost = total_km * carrier["avg_cost_mile"]
        optimized_cost = base_cost * (0.78 + cost_weight * 0.15)
        
        routes.append({
            "route_id": f"RTE-{route_num+1:03d}",
            "origin": origin["name"],
            "dest": dest["name"],
            "stops": n_stops + 1,
            "total_km": round(total_km, 0),
            "base_cost": round(base_cost, 0),
            "optimized_cost": round(optimized_cost, 0),
            "savings": round(base_cost - optimized_cost, 0),
            "savings_pct": round((1 - optimized_cost / base_cost) * 100, 1),
            "carrier": carrier["name"],
            "on_time_prob": round(carrier["ontime_pct"] * 100, 1),
            "co2_kg": round(total_km * 0.12, 0),
            "all_lats": all_lats,
            "all_lons": all_lons,
        })
    
    c1, c2 = st.columns([3, 1])
    
    with c1:
        # Map of routes
        fig_route_map = go.Figure()
        
        route_colors = ["#00D4AA", "#FFB830", "#FF4757", "#7B5EA7", "#4FC3F7"]
        
        for i, route in enumerate(routes):
            color = route_colors[i % len(route_colors)]
            
            # Route line
            fig_route_map.add_trace(go.Scattergeo(
                lat=route["all_lats"],
                lon=route["all_lons"],
                mode="lines+markers",
                name=route["route_id"],
                line=dict(width=2.5, color=color),
                marker=dict(size=[12] + [8]*(len(route["all_lats"])-2) + [12], 
                           color=color, symbol=["square"] + ["circle"]*(len(route["all_lats"])-2) + ["diamond"],
                           line=dict(width=1.5, color="white")),
                text=[route["origin"]] + [f"Stop {j+1}" for j in range(len(route["all_lats"])-2)] + [route["dest"]],
                hovertemplate="%{text}<extra>" + route["route_id"] + "</extra>",
            ))
        
        fig_route_map.update_layout(
            geo=dict(
                scope="usa",
                bgcolor="rgba(10,22,40,0)",
                showland=True, landcolor="#112240",
                showcoastlines=True, coastlinecolor="rgba(0,212,170,0.3)",
                showstates=True, statecolor="rgba(0,212,170,0.1)",
                showcountries=True, countrycolor="rgba(0,212,170,0.3)",
                projection_type="albers usa",
            ),
            paper_bgcolor="rgba(0,0,0,0)",
            legend=dict(orientation="h", y=-0.05, bgcolor="rgba(0,0,0,0)", font=dict(size=10, color="#8892A4")),
            margin=dict(l=0, r=0, t=0, b=0),
            height=420,
            font=dict(family="Space Grotesk"),
        )
        st.plotly_chart(fig_route_map, use_container_width=True)
    
    with c2:
        st.markdown('<div class="section-header">Route Summary</div>', unsafe_allow_html=True)
        
        total_savings = sum(r["savings"] for r in routes)
        total_co2_saved = sum(r["co2_kg"] * 0.22 for r in routes)
        
        st.metric("Total Routes", f"{len(routes)}")
        st.metric("Optimization Savings", f"${total_savings:,.0f}")
        st.metric("CO₂ Reduction", f"{total_co2_saved:,.0f} kg")
        
        st.markdown("---")
        for route in routes:
            st.markdown(f"""
            <div style="background:rgba(17,34,64,0.9);border-radius:8px;padding:10px;margin-bottom:8px;
                        border-left:3px solid {route_colors[routes.index(route)]}">
                <div style="font-size:0.75rem;font-weight:700;color:#E2E8F0">{route['route_id']}</div>
                <div style="font-size:0.65rem;color:#8892A4">{route['origin']} → {route['dest']}</div>
                <div style="font-size:0.7rem;color:#00D4AA;font-weight:600">${route['savings']:,} saved ({route['savings_pct']}%)</div>
                <div style="font-size:0.65rem;color:#8892A4">{route['total_km']:,.0f} km · {route['stops']} stops</div>
            </div>
            """, unsafe_allow_html=True)
    
    # Route table
    st.markdown('<div class="section-header" style="margin-top:8px">Route Details</div>', unsafe_allow_html=True)
    routes_df = pd.DataFrame([{
        "Route": r["route_id"], "Origin": r["origin"], "Destination": r["dest"],
        "Carrier": r["carrier"], "Stops": r["stops"], "Distance (km)": r["total_km"],
        "Base Cost ($)": r["base_cost"], "Optimized ($)": r["optimized_cost"],
        "Savings ($)": r["savings"], "On-Time %": r["on_time_prob"],
    } for r in routes])
    st.dataframe(routes_df, use_container_width=True,
                 column_config={
                     "Savings ($)": st.column_config.NumberColumn(format="$%.0f"),
                     "Base Cost ($)": st.column_config.NumberColumn(format="$%.0f"),
                     "Optimized ($)": st.column_config.NumberColumn(format="$%.0f"),
                     "On-Time %": st.column_config.ProgressColumn(min_value=0, max_value=100, format="%.1f%%"),
                 })

with tab2:
    st.markdown('<div class="section-header">Carrier Load Balancing</div>', unsafe_allow_html=True)
    
    # Simulate carrier allocations
    np.random.seed(42)
    total_volume = 1000
    
    current_alloc = {c["name"]: int(total_volume * np.random.uniform(0.05, 0.3)) for c in CARRIER_DATA}
    # Normalize
    total = sum(current_alloc.values())
    current_alloc = {k: int(v / total * total_volume) for k, v in current_alloc.items()}
    
    # Optimized allocation based on weights
    def optimize_allocation(cost_w, service_w, carbon_w):
        scores = {}
        for c in CARRIER_DATA:
            cost_score = 1 - (c["avg_cost_mile"] - 2.0) / 1.5
            svc_score = c["ontime_pct"]
            cap_score = {"High": 1.0, "Medium": 0.7, "Low": 0.4}.get(c["capacity"], 0.5)
            scores[c["name"]] = cost_score * cost_w + svc_score * service_w + cap_score * carbon_w
        
        total_score = sum(scores.values())
        return {k: int(v / total_score * total_volume) for k, v in scores.items()}
    
    optimized_alloc = optimize_allocation(cost_weight, service_weight, carbon_weight)
    
    c1, c2 = st.columns(2)
    
    with c1:
        # Current allocation
        curr_df = pd.DataFrame(list(current_alloc.items()), columns=["Carrier", "Volume"])
        fig_curr = px.pie(curr_df, values="Volume", names="Carrier",
                          title="Current Allocation",
                          color_discrete_sequence=["#00D4AA","#FFB830","#FF4757","#7B5EA7","#4FC3F7","#A8E6CF","#FF8C94","#98D8C8"],
                          hole=0.5)
        fig_curr.update_layout(
            paper_bgcolor="rgba(0,0,0,0)", font=dict(family="Space Grotesk", color="#8892A4"),
            legend=dict(font=dict(size=10), bgcolor="rgba(0,0,0,0)"),
            margin=dict(l=0, r=0, t=40, b=0), height=300,
        )
        st.plotly_chart(fig_curr, use_container_width=True)
    
    with c2:
        # Optimized allocation
        opt_df = pd.DataFrame(list(optimized_alloc.items()), columns=["Carrier", "Volume"])
        fig_opt = px.pie(opt_df, values="Volume", names="Carrier",
                         title=f"Optimized Allocation (Cost:{cost_weight:.0%} / Service:{service_weight:.0%} / Carbon:{carbon_weight:.0%})",
                         color_discrete_sequence=["#00D4AA","#FFB830","#FF4757","#7B5EA7","#4FC3F7","#A8E6CF","#FF8C94","#98D8C8"],
                         hole=0.5)
        fig_opt.update_layout(
            paper_bgcolor="rgba(0,0,0,0)", font=dict(family="Space Grotesk", color="#8892A4"),
            legend=dict(font=dict(size=10), bgcolor="rgba(0,0,0,0)"),
            margin=dict(l=0, r=0, t=40, b=0), height=300,
        )
        st.plotly_chart(fig_opt, use_container_width=True)
    
    # Shift comparison
    comp_data = []
    for carrier_name in current_alloc:
        curr = current_alloc.get(carrier_name, 0)
        opt = optimized_alloc.get(carrier_name, 0)
        comp_data.append({"Carrier": carrier_name, "Current": curr, "Optimized": opt, "Change": opt - curr})
    
    comp_df = pd.DataFrame(comp_data).sort_values("Change")
    
    fig_change = go.Figure()
    fig_change.add_trace(go.Bar(
        x=comp_df["Carrier"], y=comp_df["Change"],
        marker_color=[("#00D4AA" if v > 0 else "#FF4757") for v in comp_df["Change"]],
        text=[f"{v:+d}" for v in comp_df["Change"]],
        textposition="outside", textfont=dict(size=11, color="#E2E8F0"),
    ))
    fig_change.add_hline(y=0, line_color="rgba(255,255,255,0.3)")
    fig_change.update_layout(
        title="Volume Shift: Current → Optimized",
        paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="rgba(0,0,0,0)",
        font=dict(family="Space Grotesk", color="#8892A4"),
        margin=dict(l=0, r=0, t=40, b=0), height=250,
        xaxis=dict(showgrid=False, tickangle=-30, tickfont=dict(size=10)),
        yaxis=dict(showgrid=False),
    )
    st.plotly_chart(fig_change, use_container_width=True)

with tab3:
    st.markdown('<div class="section-header">Backhaul Opportunity Detection</div>', unsafe_allow_html=True)
    
    st.markdown("""
    <div style="background:rgba(0,212,170,0.06);border:1px solid rgba(0,212,170,0.2);border-radius:10px;padding:14px;margin-bottom:16px;font-size:0.85rem;color:#8892A4">
        🚛 <strong style="color:#E2E8F0">Backhaul opportunities</strong> reduce empty miles by matching return loads for outbound trucks.
        The AI has identified the following opportunities to improve utilization and reduce costs.
    </div>
    """, unsafe_allow_html=True)
    
    # Generate backhaul opportunities
    np.random.seed(99)
    backhauls = []
    for i in range(8):
        outbound_wh = WAREHOUSE_DATA[i % len(WAREHOUSE_DATA)]
        return_wh = WAREHOUSE_DATA[(i + 2) % len(WAREHOUSE_DATA)]
        distance = np.random.uniform(400, 1800)
        payload = np.random.uniform(5000, 25000)
        revenue = payload / 1000 * distance * 0.8
        savings = distance * 1.5  # vs empty run
        
        backhauls.append({
            "id": f"BH-{i+1:03d}",
            "outbound": outbound_wh["name"],
            "return": return_wh["name"],
            "distance_km": round(distance),
            "payload_kg": round(payload),
            "revenue": round(revenue),
            "cost_savings": round(savings),
            "match_score": round(np.random.uniform(70, 98), 1),
            "departure": (datetime.now() + timedelta(hours=np.random.randint(2, 48))).strftime("%m/%d %H:%M"),
        })
    
    backhauls.sort(key=lambda x: x["match_score"], reverse=True)
    
    bh_df = pd.DataFrame(backhauls)
    
    k1, k2, k3 = st.columns(3)
    k1.metric("Opportunities Found", f"{len(backhauls)}")
    k2.metric("Total Revenue Potential", f"${sum(b['revenue'] for b in backhauls):,.0f}")
    k3.metric("Total Cost Savings", f"${sum(b['cost_savings'] for b in backhauls):,.0f}")
    
    # Bubble chart: match score vs savings
    fig_bh = px.scatter(
        bh_df, x="cost_savings", y="match_score",
        size="revenue", color="match_score",
        hover_name="id",
        hover_data={"outbound": True, "return": True, "distance_km": True},
        color_continuous_scale=[[0, "#FF4757"], [0.5, "#FFB830"], [1, "#00D4AA"]],
        labels={"cost_savings": "Cost Savings ($)", "match_score": "AI Match Score"},
        title="Backhaul Opportunity Matrix",
    )
    fig_bh.update_layout(
        paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="rgba(0,0,0,0)",
        font=dict(family="Space Grotesk", color="#8892A4"),
        margin=dict(l=0, r=0, t=40, b=0), height=300,
        coloraxis_showscale=False,
        xaxis=dict(showgrid=True, gridcolor="rgba(255,255,255,0.05)", tickprefix="$"),
        yaxis=dict(showgrid=True, gridcolor="rgba(255,255,255,0.05)", ticksuffix="%"),
    )
    st.plotly_chart(fig_bh, use_container_width=True)
    
    # Table
    display_bh = bh_df[["id", "outbound", "return", "departure", "distance_km", 
                          "payload_kg", "revenue", "cost_savings", "match_score"]].copy()
    display_bh.columns = ["ID", "Outbound From", "Return To", "Departure", "Distance (km)",
                           "Payload (kg)", "Revenue ($)", "Savings ($)", "Match Score"]
    
    st.dataframe(display_bh, use_container_width=True,
                 column_config={
                     "Revenue ($)": st.column_config.NumberColumn(format="$%.0f"),
                     "Savings ($)": st.column_config.NumberColumn(format="$%.0f"),
                     "Match Score": st.column_config.ProgressColumn(min_value=0, max_value=100, format="%.1f"),
                 })
    
    c1, c2 = st.columns(2)
    with c1:
        if st.button("✅ Accept Top 5 Opportunities", use_container_width=True):
            st.success("Top 5 backhaul loads accepted and dispatched!")
    with c2:
        if st.button("📤 Share with Fleet Managers", use_container_width=True):
            st.info("Backhaul opportunities shared with fleet management team.")
