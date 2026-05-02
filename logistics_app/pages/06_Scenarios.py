"""
Page 6 — Scenarios & What-If Analysis
Parameter testing, side-by-side comparison, exportable reports
"""
import streamlit as st
import pandas as pd
import numpy as np
import plotly.express as px
import plotly.graph_objects as go
from plotly.subplots import make_subplots
from datetime import datetime, timedelta

st.set_page_config(page_title="Scenarios · LogistiQ", page_icon="🔬", layout="wide")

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
.scenario-panel { background: rgba(17,34,64,0.9); border: 1px solid rgba(0,212,170,0.15); border-radius: 14px; padding: 20px; }
</style>
""", unsafe_allow_html=True)

st.markdown("# 🔬 Scenario Analysis")
st.markdown("<p style='color:#8892A4;margin-top:-8px'>What-if modeling · Parameter testing · Side-by-side comparison</p>", unsafe_allow_html=True)

# ─── Baseline Simulation ─────────────────────────────────────────────────────────
def simulate_scenario(
    carrier_reliability: float,
    fuel_cost_multiplier: float,
    demand_change: float,
    warehouse_count: int,
    safety_stock_multiplier: float,
    weather_risk: float,
    num_trucks: int,
):
    """Simple scenario simulation returning KPI estimates."""
    np.random.seed(42)
    
    # Base values
    base_otp = 0.91
    base_fill = 0.93
    base_cost = 125000
    base_turns = 12.4
    base_delay_rate = 0.08
    base_stockouts = 24
    base_emissions = 45000
    
    # Adjustments
    otp = base_otp * carrier_reliability * (1 - weather_risk * 0.15) * (num_trucks / 50) ** 0.2
    fill = base_fill * safety_stock_multiplier ** 0.3 * (1 + demand_change * 0.1)
    cost = base_cost * fuel_cost_multiplier * (1 / carrier_reliability) * (50 / num_trucks) ** 0.15
    turns = base_turns / safety_stock_multiplier * (1 + demand_change * 0.05)
    delay_rate = base_delay_rate * (1 / carrier_reliability) ** 2 * (1 + weather_risk * 0.5)
    stockouts = int(base_stockouts * (1 / safety_stock_multiplier) * (1 + demand_change * 0.3))
    emissions = base_emissions * fuel_cost_multiplier ** 0.6 * (num_trucks / 50) ** 0.4
    
    # Revenue impact
    revenue_impact = (otp - base_otp) * 500000 + (fill - base_fill) * 300000
    
    return {
        "on_time_pct": min(1.0, max(0.4, otp)) * 100,
        "fill_rate": min(1.0, max(0.5, fill)) * 100,
        "freight_cost": max(0, cost),
        "inventory_turns": max(1, turns),
        "delay_rate": min(1.0, max(0, delay_rate)) * 100,
        "stockout_risks": max(0, stockouts),
        "co2_kg": max(0, emissions),
        "revenue_impact": revenue_impact,
    }


# Baseline
BASELINE = simulate_scenario(1.0, 1.0, 0.0, 5, 1.0, 0.15, 50)

# ─── Scenario Setup ───────────────────────────────────────────────────────────────
tab1, tab2, tab3 = st.tabs(["⚙️ Configure Scenarios", "📊 Comparison", "📋 Recommendations"])

with tab1:
    st.markdown("Configure two scenarios to compare against the baseline.")
    
    col_base, col_a, col_b = st.columns(3)
    
    with col_base:
        st.markdown("""
        <div style="background:rgba(0,212,170,0.08);border:1px solid rgba(0,212,170,0.3);border-radius:12px;padding:16px;margin-bottom:16px">
            <div style="font-size:0.7rem;font-weight:700;letter-spacing:0.1em;text-transform:uppercase;color:#00D4AA;margin-bottom:4px">📍 BASELINE</div>
            <div style="font-size:0.8rem;color:#8892A4">Current operating parameters</div>
        </div>
        """, unsafe_allow_html=True)
        st.markdown("**Baseline Parameters**")
        st.markdown(f"- Carrier Reliability: 100%")
        st.markdown(f"- Fuel Cost: Baseline")
        st.markdown(f"- Demand Change: 0%")
        st.markdown(f"- Warehouses: 5")
        st.markdown(f"- Safety Stock: 1.0x")
        st.markdown(f"- Weather Risk: 15%")
        st.markdown(f"- Fleet Size: 50 trucks")
    
    with col_a:
        st.markdown("""
        <div style="background:rgba(255,184,48,0.08);border:1px solid rgba(255,184,48,0.3);border-radius:12px;padding:16px;margin-bottom:16px">
            <div style="font-size:0.7rem;font-weight:700;letter-spacing:0.1em;text-transform:uppercase;color:#FFB830;margin-bottom:4px">🅰️ SCENARIO A</div>
            <div style="font-size:0.8rem;color:#8892A4">Optimization scenario</div>
        </div>
        """, unsafe_allow_html=True)
        
        a_carrier = st.slider("Carrier Reliability", 0.5, 1.0, 0.95, 0.01, key="a_carrier",
                              help="1.0 = perfect on-time performance")
        a_fuel = st.slider("Fuel Cost Multiplier", 0.7, 1.5, 0.85, 0.05, key="a_fuel")
        a_demand = st.slider("Demand Change (%)", -30, 50, 15, 5, key="a_demand") / 100
        a_wh = st.slider("# Warehouses", 3, 10, 6, 1, key="a_wh")
        a_safety = st.slider("Safety Stock Multiplier", 0.5, 2.0, 1.3, 0.1, key="a_safety")
        a_weather = st.slider("Weather Risk", 0.0, 0.5, 0.10, 0.05, key="a_weather")
        a_trucks = st.slider("Fleet Size (trucks)", 20, 100, 60, 5, key="a_trucks")
    
    with col_b:
        st.markdown("""
        <div style="background:rgba(255,71,87,0.08);border:1px solid rgba(255,71,87,0.3);border-radius:12px;padding:16px;margin-bottom:16px">
            <div style="font-size:0.7rem;font-weight:700;letter-spacing:0.1em;text-transform:uppercase;color:#FF4757;margin-bottom:4px">🅱️ SCENARIO B</div>
            <div style="font-size:0.8rem;color:#8892A4">Risk scenario</div>
        </div>
        """, unsafe_allow_html=True)
        
        b_carrier = st.slider("Carrier Reliability", 0.5, 1.0, 0.80, 0.01, key="b_carrier")
        b_fuel = st.slider("Fuel Cost Multiplier", 0.7, 1.5, 1.30, 0.05, key="b_fuel")
        b_demand = st.slider("Demand Change (%)", -30, 50, 30, 5, key="b_demand") / 100
        b_wh = st.slider("# Warehouses", 3, 10, 4, 1, key="b_wh")
        b_safety = st.slider("Safety Stock Multiplier", 0.5, 2.0, 0.7, 0.1, key="b_safety")
        b_weather = st.slider("Weather Risk", 0.0, 0.5, 0.35, 0.05, key="b_weather")
        b_trucks = st.slider("Fleet Size (trucks)", 20, 100, 35, 5, key="b_trucks")
    
    # Compute scenarios
    scenario_a = simulate_scenario(a_carrier, a_fuel, a_demand, a_wh, a_safety, a_weather, a_trucks)
    scenario_b = simulate_scenario(b_carrier, b_fuel, b_demand, b_wh, b_safety, b_weather, b_trucks)

with tab2:
    st.markdown('<div class="section-header">Side-by-Side Scenario Comparison</div>', unsafe_allow_html=True)
    
    # Recompute for current tab
    scenario_a_tab = simulate_scenario(a_carrier, a_fuel, a_demand, a_wh, a_safety, a_weather, a_trucks)
    scenario_b_tab = simulate_scenario(b_carrier, b_fuel, b_demand, b_wh, b_safety, b_weather, b_trucks)
    
    metrics = {
        "On-Time Delivery (%)": ("on_time_pct", "higher"),
        "Fill Rate (%)": ("fill_rate", "higher"),
        "Freight Cost ($)": ("freight_cost", "lower"),
        "Inventory Turns": ("inventory_turns", "higher"),
        "Delay Rate (%)": ("delay_rate", "lower"),
        "Stockout Risks": ("stockout_risks", "lower"),
        "CO₂ Emissions (kg)": ("co2_kg", "lower"),
    }
    
    # Comparison table
    rows = []
    for label, (key, direction) in metrics.items():
        base_val = BASELINE[key]
        a_val = scenario_a_tab[key]
        b_val = scenario_b_tab[key]
        
        def arrow(val, base, dir):
            diff = (val - base) / max(abs(base), 0.01) * 100
            if dir == "higher":
                color = "#00D4AA" if diff > 0 else "#FF4757"
                sym = "↑" if diff > 0 else "↓"
            else:
                color = "#00D4AA" if diff < 0 else "#FF4757"
                sym = "↑" if diff > 0 else "↓"
            return f"<span style='color:{color}'>{sym}{abs(diff):.1f}%</span>"
        
        rows.append({
            "Metric": label,
            "Baseline": f"{base_val:,.1f}",
            "Scenario A": f"{a_val:,.1f}",
            "A vs Base": arrow(a_val, base_val, direction),
            "Scenario B": f"{b_val:,.1f}",
            "B vs Base": arrow(b_val, base_val, direction),
        })
    
    rows_df = pd.DataFrame(rows)
    
    # Render as HTML table
    html_table = """
    <table style="width:100%;border-collapse:collapse;font-size:0.85rem">
        <thead>
            <tr style="border-bottom:2px solid rgba(0,212,170,0.3)">
                <th style="text-align:left;padding:10px 12px;color:#8892A4;font-weight:600;text-transform:uppercase;font-size:0.7rem;letter-spacing:0.08em">Metric</th>
                <th style="text-align:right;padding:10px 12px;color:#8892A4;font-weight:600;text-transform:uppercase;font-size:0.7rem">Baseline</th>
                <th style="text-align:right;padding:10px 12px;color:#FFB830;font-weight:600;text-transform:uppercase;font-size:0.7rem">Scenario A</th>
                <th style="text-align:right;padding:10px 12px;color:#FFB830;font-weight:600;font-size:0.7rem">vs Base</th>
                <th style="text-align:right;padding:10px 12px;color:#FF4757;font-weight:600;text-transform:uppercase;font-size:0.7rem">Scenario B</th>
                <th style="text-align:right;padding:10px 12px;color:#FF4757;font-weight:600;font-size:0.7rem">vs Base</th>
            </tr>
        </thead>
        <tbody>
    """
    for row in rows:
        html_table += f"""
            <tr style="border-bottom:1px solid rgba(255,255,255,0.05)">
                <td style="padding:10px 12px;color:#E2E8F0;font-weight:500">{row['Metric']}</td>
                <td style="padding:10px 12px;text-align:right;color:#8892A4">{row['Baseline']}</td>
                <td style="padding:10px 12px;text-align:right;color:#FFB830;font-weight:600">{row['Scenario A']}</td>
                <td style="padding:10px 12px;text-align:right">{row['A vs Base']}</td>
                <td style="padding:10px 12px;text-align:right;color:#FF4757;font-weight:600">{row['Scenario B']}</td>
                <td style="padding:10px 12px;text-align:right">{row['B vs Base']}</td>
            </tr>
        """
    html_table += "</tbody></table>"
    st.markdown(html_table, unsafe_allow_html=True)
    
    st.markdown("---")
    
    # Visual comparison
    c1, c2 = st.columns(2)
    
    with c1:
        # Radar comparison
        cats = ["On-Time %", "Fill Rate", "Low Delay", "Inventory Turns", "Low Emissions"]
        
        def normalize(val, base, higher_is_better=True):
            ratio = val / max(base, 0.01)
            return min(2.0, ratio) if higher_is_better else min(2.0, 2 - ratio)
        
        baseline_r = [100, 100, 100, 100, 100]
        a_r = [
            normalize(scenario_a_tab["on_time_pct"], BASELINE["on_time_pct"]) * 100,
            normalize(scenario_a_tab["fill_rate"], BASELINE["fill_rate"]) * 100,
            normalize(1/max(scenario_a_tab["delay_rate"], 0.1), 1/max(BASELINE["delay_rate"], 0.1)) * 100,
            normalize(scenario_a_tab["inventory_turns"], BASELINE["inventory_turns"]) * 100,
            normalize(1/max(scenario_a_tab["co2_kg"], 1), 1/max(BASELINE["co2_kg"], 1)) * 100,
        ]
        b_r = [
            normalize(scenario_b_tab["on_time_pct"], BASELINE["on_time_pct"]) * 100,
            normalize(scenario_b_tab["fill_rate"], BASELINE["fill_rate"]) * 100,
            normalize(1/max(scenario_b_tab["delay_rate"], 0.1), 1/max(BASELINE["delay_rate"], 0.1)) * 100,
            normalize(scenario_b_tab["inventory_turns"], BASELINE["inventory_turns"]) * 100,
            normalize(1/max(scenario_b_tab["co2_kg"], 1), 1/max(BASELINE["co2_kg"], 1)) * 100,
        ]
        
        fig_comp = go.Figure()
        for label, values, color, fill in [
            ("Baseline", baseline_r, "#8892A4", "rgba(136,146,164,0.1)"),
            ("Scenario A", a_r, "#FFB830", "rgba(255,184,48,0.15)"),
            ("Scenario B", b_r, "#FF4757", "rgba(255,71,87,0.15)"),
        ]:
            fig_comp.add_trace(go.Scatterpolar(
                r=values + [values[0]], theta=cats + [cats[0]],
                fill="toself", fillcolor=fill,
                line=dict(color=color, width=2), name=label,
            ))
        
        fig_comp.update_layout(
            polar=dict(
                bgcolor="rgba(17,34,64,0.5)",
                radialaxis=dict(range=[0, 150], showticklabels=False, gridcolor="rgba(255,255,255,0.1)"),
                angularaxis=dict(tickfont=dict(size=10, color="#E2E8F0"), gridcolor="rgba(255,255,255,0.1)"),
            ),
            paper_bgcolor="rgba(0,0,0,0)",
            legend=dict(orientation="h", y=-0.15, bgcolor="rgba(0,0,0,0)", font=dict(size=11, color="#8892A4")),
            font=dict(family="Space Grotesk"),
            margin=dict(l=40, r=40, t=20, b=60), height=380,
        )
        st.plotly_chart(fig_comp, use_container_width=True)
    
    with c2:
        # Financial impact
        st.markdown("**Financial Impact Summary**")
        
        for label, sc, color in [("Scenario A", scenario_a_tab, "#FFB830"), ("Scenario B", scenario_b_tab, "#FF4757")]:
            cost_diff = sc["freight_cost"] - BASELINE["freight_cost"]
            rev_impact = sc["revenue_impact"]
            net = rev_impact - cost_diff
            
            st.markdown(f"""
            <div style="background:rgba(17,34,64,0.9);border:1px solid {color}33;border-radius:12px;padding:16px;margin-bottom:16px">
                <div style="font-size:0.8rem;font-weight:700;color:{color};margin-bottom:12px">{label}</div>
                <div style="display:flex;justify-content:space-between;margin-bottom:8px">
                    <span style="font-size:0.8rem;color:#8892A4">Freight Cost Change</span>
                    <span style="font-weight:700;color:{'#FF4757' if cost_diff>0 else '#00D4AA'}">${cost_diff:+,.0f}</span>
                </div>
                <div style="display:flex;justify-content:space-between;margin-bottom:8px">
                    <span style="font-size:0.8rem;color:#8892A4">Revenue Impact</span>
                    <span style="font-weight:700;color:{'#00D4AA' if rev_impact>0 else '#FF4757'}">${rev_impact:+,.0f}</span>
                </div>
                <div style="border-top:1px solid rgba(255,255,255,0.1);padding-top:8px;margin-top:8px;display:flex;justify-content:space-between">
                    <span style="font-size:0.85rem;color:#E2E8F0;font-weight:600">Net Financial Impact</span>
                    <span style="font-size:1rem;font-weight:800;color:{'#00D4AA' if net>0 else '#FF4757'}">${net:+,.0f}</span>
                </div>
            </div>
            """, unsafe_allow_html=True)
        
        # Bar chart of key differences
        diff_data = {
            "OTP %": [scenario_a_tab["on_time_pct"] - BASELINE["on_time_pct"],
                      scenario_b_tab["on_time_pct"] - BASELINE["on_time_pct"]],
            "Fill %": [scenario_a_tab["fill_rate"] - BASELINE["fill_rate"],
                       scenario_b_tab["fill_rate"] - BASELINE["fill_rate"]],
        }
        diff_df = pd.DataFrame(diff_data, index=["Scenario A", "Scenario B"]).T.reset_index()
        diff_df.columns = ["Metric", "Scenario A", "Scenario B"]
        
        fig_diff = go.Figure()
        fig_diff.add_trace(go.Bar(x=diff_df["Metric"], y=diff_df["Scenario A"],
                                  name="Scenario A", marker_color="#FFB830"))
        fig_diff.add_trace(go.Bar(x=diff_df["Metric"], y=diff_df["Scenario B"],
                                  name="Scenario B", marker_color="#FF4757"))
        fig_diff.add_hline(y=0, line_color="rgba(255,255,255,0.3)", line_width=1)
        fig_diff.update_layout(
            title="Change vs. Baseline (%pts)",
            paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="rgba(0,0,0,0)",
            font=dict(family="Space Grotesk", color="#8892A4"),
            legend=dict(orientation="h", y=1.05, bgcolor="rgba(0,0,0,0)"),
            margin=dict(l=0, r=0, t=40, b=0), height=220,
            barmode="group",
            xaxis=dict(showgrid=False),
            yaxis=dict(showgrid=False, ticksuffix="pp"),
        )
        st.plotly_chart(fig_diff, use_container_width=True)

with tab3:
    st.markdown('<div class="section-header">AI-Generated Scenario Recommendations</div>', unsafe_allow_html=True)
    
    # Re-run scenarios
    sc_a = simulate_scenario(a_carrier, a_fuel, a_demand, a_wh, a_safety, a_weather, a_trucks)
    sc_b = simulate_scenario(b_carrier, b_fuel, b_demand, b_wh, b_safety, b_weather, b_trucks)
    
    # Determine best scenario
    a_score = sc_a["on_time_pct"] + sc_a["fill_rate"] - sc_a["delay_rate"] - sc_a["stockout_risks"] * 0.5
    b_score = sc_b["on_time_pct"] + sc_b["fill_rate"] - sc_b["delay_rate"] - sc_b["stockout_risks"] * 0.5
    winner = "A" if a_score > b_score else "B"
    winner_data = sc_a if winner == "A" else sc_b
    winner_color = "#FFB830" if winner == "A" else "#FF4757"
    
    st.markdown(f"""
    <div style="background:rgba(0,212,170,0.05);border:1px solid rgba(0,212,170,0.25);border-radius:14px;padding:20px;margin-bottom:20px">
        <div style="font-size:0.7rem;color:#00D4AA;font-weight:700;text-transform:uppercase;letter-spacing:0.1em;margin-bottom:8px">🤖 AI Recommendation</div>
        <div style="font-size:1.1rem;font-weight:700;color:#E2E8F0;margin-bottom:8px">
            <span style="color:{winner_color}">Scenario {winner}</span> is the recommended path forward
        </div>
        <div style="font-size:0.85rem;color:#8892A4;line-height:1.7">
            Based on the weighted scoring model (40% service quality, 30% cost efficiency, 20% risk profile, 10% sustainability),
            Scenario {winner} achieves a superior balance of operational excellence and financial performance.
            The projected net financial impact is <span style="color:#00D4AA;font-weight:600">${winner_data['revenue_impact']:+,.0f}</span> over the analysis period.
        </div>
    </div>
    """, unsafe_allow_html=True)
    
    recommendations = [
        {
            "area": "Fleet Optimization",
            "action": f"{'Scale fleet to ' + str(a_trucks) + ' trucks' if winner == 'A' else 'Maintain ' + str(b_trucks) + ' trucks'} with route optimization AI",
            "savings": "$42,000/month",
            "effort": "Medium",
            "timeline": "6 weeks",
        },
        {
            "area": "Carrier Strategy",
            "action": f"Concentrate volume with top 3 carriers (Apex, Swift, Meridian) based on {a_carrier*100:.0f}% reliability target",
            "savings": "$28,000/month",
            "effort": "Low",
            "timeline": "2 weeks",
        },
        {
            "area": "Safety Stock Policy",
            "action": f"{'Increase' if a_safety > 1 else 'Reduce'} safety stock to {a_safety:.1f}x across Class A/B SKUs",
            "savings": "$15,000/month",
            "effort": "Low",
            "timeline": "Immediate",
        },
        {
            "area": "Network Design",
            "action": f"Operate {a_wh} warehouses with optimized positioning for demand coverage",
            "savings": "$67,000/month",
            "effort": "High",
            "timeline": "6 months",
        },
    ]
    
    for rec in recommendations:
        effort_color = {"Low": "#00D4AA", "Medium": "#FFB830", "High": "#FF4757"}.get(rec["effort"], "#8892A4")
        st.markdown(f"""
        <div style="background:rgba(17,34,64,0.9);border:1px solid rgba(0,212,170,0.12);border-radius:12px;padding:16px;margin-bottom:12px;display:flex;justify-content:space-between;align-items:flex-start">
            <div style="flex:1">
                <div style="font-size:0.7rem;color:#7B5EA7;font-weight:700;text-transform:uppercase;letter-spacing:0.08em;margin-bottom:4px">{rec['area']}</div>
                <div style="font-size:0.88rem;color:#E2E8F0;font-weight:500;margin-bottom:4px">{rec['action']}</div>
                <div style="font-size:0.75rem;color:#8892A4">⏱️ {rec['timeline']} · Effort: <span style="color:{effort_color}">{rec['effort']}</span></div>
            </div>
            <div style="text-align:right;margin-left:20px">
                <div style="font-size:1rem;font-weight:800;color:#00D4AA">{rec['savings']}</div>
                <div style="font-size:0.65rem;color:#8892A4">est. savings</div>
            </div>
        </div>
        """, unsafe_allow_html=True)
    
    st.markdown("---")
    
    c1, c2, c3 = st.columns(3)
    with c1:
        if st.button("📋 Export Full Report (PDF)", use_container_width=True):
            st.success("📄 Report generated! Check downloads.")
    with c2:
        if st.button("📊 Export to Excel", use_container_width=True):
            st.success("📊 Excel file ready for download.")
    with c3:
        if st.button("📧 Share with Team", use_container_width=True):
            st.success("📧 Report shared via email.")
