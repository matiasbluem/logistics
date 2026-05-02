"""
Page 3 — Warehouse Management
Inventory matrix, stockout risk, replenishment
"""
import streamlit as st
import pandas as pd
import numpy as np
import plotly.express as px
import plotly.graph_objects as go
from datetime import datetime, timedelta

st.set_page_config(page_title="Warehouse · LogistiQ", page_icon="🏭", layout="wide")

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

st.markdown("# 🏭 Warehouse Management")
st.markdown("<p style='color:#8892A4;margin-top:-8px'>Inventory intelligence · Replenishment optimizer · Stock risk management</p>", unsafe_allow_html=True)

@st.cache_data(ttl=300, show_spinner=False)
def load_inv():
    from simulation import generate_inventory
    return generate_inventory(seed=42)

inventory = load_inv()

# Sidebar filters
with st.sidebar:
    st.markdown("**Filters**")
    from simulation import WAREHOUSE_DATA
    selected_wh = st.multiselect("Warehouse", [w["name"] for w in WAREHOUSE_DATA],
                                 default=[w["name"] for w in WAREHOUSE_DATA])
    selected_cat = st.multiselect("Category", inventory["category"].unique().tolist(),
                                  default=inventory["category"].unique().tolist())
    selected_abc = st.multiselect("ABC Class", ["A", "B", "C"], default=["A", "B", "C"])
    selected_risk = st.multiselect("Risk Level", ["Critical", "High", "Medium", "Low"],
                                   default=["Critical", "High", "Medium", "Low"])

inv = inventory[
    inventory["warehouse_name"].isin(selected_wh) &
    inventory["category"].isin(selected_cat) &
    inventory["abc_class"].isin(selected_abc) &
    inventory["stockout_risk"].isin(selected_risk)
].copy()

# ─── KPIs ────────────────────────────────────────────────────────────────────────
k1, k2, k3, k4, k5 = st.columns(5)
k1.metric("Total SKUs", f"{len(inv):,}")
k2.metric("Total Inventory Value", f"${inv['total_value'].sum():,.0f}")
k3.metric("Avg Days of Supply", f"{inv['days_of_supply'].mean():.1f}")
k4.metric("Critical Stockouts", f"{(inv['stockout_risk']=='Critical').sum():,}")
k5.metric("Avg Fill Rate", f"{inv['fill_rate'].mean()*100:.1f}%")

st.markdown("---")

tab1, tab2, tab3, tab4 = st.tabs(["📦 Inventory Matrix", "⚠️ Risk Heatmap", "🔄 Replenishment", "📈 ABC Analysis"])

with tab1:
    st.markdown('<div class="section-header">Multi-Warehouse Inventory Overview</div>', unsafe_allow_html=True)
    
    c1, c2 = st.columns([2, 1])
    
    with c1:
        # Category value by warehouse
        cat_wh = inv.groupby(["warehouse_name", "category"])["total_value"].sum().reset_index()
        fig_bar = px.bar(cat_wh, x="warehouse_name", y="total_value", color="category",
                         barmode="stack",
                         color_discrete_sequence=["#00D4AA", "#FFB830", "#FF4757", "#7B5EA7", "#4FC3F7", "#A8E6CF"],
                         labels={"total_value": "Inventory Value ($)", "warehouse_name": "Warehouse"})
        fig_bar.update_layout(
            paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="rgba(0,0,0,0)",
            font=dict(family="Space Grotesk", color="#8892A4"),
            legend=dict(orientation="h", y=1.05, bgcolor="rgba(0,0,0,0)", font=dict(size=10)),
            margin=dict(l=0, r=0, t=30, b=0), height=320,
            xaxis=dict(showgrid=False, tickangle=-15),
            yaxis=dict(showgrid=False, tickprefix="$"),
        )
        st.plotly_chart(fig_bar, use_container_width=True)
    
    with c2:
        # Fill rate by warehouse
        fr = inv.groupby("warehouse_name")["fill_rate"].mean().reset_index()
        fr["fill_pct"] = (fr["fill_rate"] * 100).round(1)
        
        fig_fr = go.Figure(go.Bar(
            x=fr["fill_pct"], y=fr["warehouse_name"], orientation="h",
            marker=dict(color=fr["fill_pct"],
                       colorscale=[[0,"#FF4757"],[0.5,"#FFB830"],[1,"#00D4AA"]],
                       cmin=70, cmax=100),
            text=[f"{v:.1f}%" for v in fr["fill_pct"]],
            textposition="inside", textfont=dict(size=11, color="#0A1628"),
        ))
        fig_fr.update_layout(
            title="Fill Rate by Warehouse", title_font=dict(size=13),
            paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="rgba(0,0,0,0)",
            font=dict(family="Space Grotesk", color="#8892A4"),
            margin=dict(l=0, r=0, t=40, b=0), height=320,
            xaxis=dict(showgrid=False, showticklabels=False, range=[60, 105]),
            yaxis=dict(showgrid=False),
        )
        st.plotly_chart(fig_fr, use_container_width=True)
    
    # Data table
    st.markdown('<div class="section-header" style="margin-top:8px">Inventory Detail</div>', unsafe_allow_html=True)
    
    display = inv[["sku_id", "warehouse_name", "category", "abc_class", "current_qty",
                   "safety_stock", "reorder_point", "days_of_supply", "stockout_risk",
                   "total_value", "turnover_rate"]].copy()
    display.columns = ["SKU", "Warehouse", "Category", "ABC", "Qty", "Safety Stock",
                       "Reorder Pt", "Days Supply", "Risk", "Value ($)", "Turnover"]
    
    st.dataframe(
        display.head(100),
        use_container_width=True,
        height=350,
        column_config={
            "Value ($)": st.column_config.NumberColumn(format="$%.0f"),
            "ABC": st.column_config.TextColumn(),
            "Turnover": st.column_config.NumberColumn(format="%.1f"),
        }
    )

with tab2:
    st.markdown('<div class="section-header">Stockout Risk Heatmap</div>', unsafe_allow_html=True)
    
    # Risk matrix: warehouse × category
    risk_map = {"Critical": 3, "High": 2, "Medium": 1, "Low": 0}
    inv_copy = inv.copy()
    inv_copy["risk_score"] = inv_copy["stockout_risk"].map(risk_map)
    
    pivot = inv_copy.pivot_table(values="risk_score", index="warehouse_name",
                                  columns="category", aggfunc="mean")
    
    fig_heat = px.imshow(
        pivot,
        color_continuous_scale=[[0, "#00D4AA"], [0.33, "#7B5EA7"], [0.66, "#FFB830"], [1, "#FF4757"]],
        aspect="auto",
        zmin=0, zmax=3,
        text_auto=".1f",
    )
    fig_heat.update_layout(
        paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="rgba(0,0,0,0)",
        font=dict(family="Space Grotesk", color="#8892A4"),
        margin=dict(l=0, r=0, t=10, b=0), height=300,
        coloraxis_showscale=True,
        coloraxis_colorbar=dict(
            title="Risk Level",
            tickvals=[0, 1, 2, 3],
            ticktext=["Low", "Medium", "High", "Critical"],
            tickfont=dict(color="#8892A4"),
        )
    )
    st.plotly_chart(fig_heat, use_container_width=True)
    
    # Critical items table
    st.markdown('<div class="section-header">Critical Items Requiring Immediate Action</div>', unsafe_allow_html=True)
    critical = inv[inv["stockout_risk"] == "Critical"].nlargest(20, "total_value")
    if not critical.empty:
        disp = critical[["sku_id", "warehouse_name", "category", "current_qty",
                          "safety_stock", "days_of_supply", "total_value"]].copy()
        disp.columns = ["SKU", "Warehouse", "Category", "Current Qty", "Safety Stock", "Days Supply", "Value ($)"]
        st.dataframe(disp, use_container_width=True, height=300,
                     column_config={"Value ($)": st.column_config.NumberColumn(format="$%.0f")})
    else:
        st.success("✅ No critical stockout risks in selected filters")

with tab3:
    st.markdown('<div class="section-header">AI-Powered Replenishment Recommendations</div>', unsafe_allow_html=True)
    
    # Generate replenishment suggestions
    needs_reorder = inv[inv["current_qty"] <= inv["reorder_point"]].copy()
    needs_reorder["qty_to_order"] = (needs_reorder["max_qty"] - needs_reorder["current_qty"]).clip(lower=0)
    needs_reorder["order_value"] = needs_reorder["qty_to_order"] * needs_reorder["unit_cost"]
    needs_reorder["urgency_score"] = (
        (1 - needs_reorder["current_qty"] / needs_reorder["reorder_point"].clip(lower=1)) * 100
    ).clip(0, 100)
    
    top_recs = needs_reorder.nlargest(15, "urgency_score")
    
    c1, c2 = st.columns([3, 1])
    
    with c1:
        if not top_recs.empty:
            fig_rep = px.scatter(
                top_recs, x="days_of_supply", y="urgency_score",
                size="order_value", color="stockout_risk",
                hover_name="sku_id",
                color_discrete_map={"Critical": "#FF4757", "High": "#FFB830", "Medium": "#7B5EA7", "Low": "#00D4AA"},
                labels={"days_of_supply": "Days of Supply Remaining", 
                        "urgency_score": "Urgency Score",
                        "order_value": "Recommended Order Value ($)"},
                title="Replenishment Priority Matrix",
            )
            fig_rep.add_vline(x=7, line_dash="dot", line_color="#FF4757",
                              annotation_text="7-day threshold", annotation_font_color="#FF4757")
            fig_rep.update_layout(
                paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="rgba(0,0,0,0)",
                font=dict(family="Space Grotesk", color="#8892A4"),
                margin=dict(l=0, r=0, t=40, b=0), height=350,
                xaxis=dict(showgrid=True, gridcolor="rgba(255,255,255,0.05)"),
                yaxis=dict(showgrid=True, gridcolor="rgba(255,255,255,0.05)"),
            )
            st.plotly_chart(fig_rep, use_container_width=True)
    
    with c2:
        st.markdown("**Summary**")
        st.metric("SKUs Below Reorder", f"{len(needs_reorder):,}")
        st.metric("Total Order Value", f"${needs_reorder['order_value'].sum():,.0f}")
        st.metric("Critical Items", f"{(needs_reorder['stockout_risk']=='Critical').sum():,}")
        
        st.markdown("---")
        if st.button("📋 Generate PO", use_container_width=True):
            st.success("Purchase orders generated!")
        if st.button("📧 Alert Suppliers", use_container_width=True):
            st.info("Supplier alerts sent")
        if st.button("⚡ Auto-Replenish", use_container_width=True):
            st.success("Auto-replenishment activated")
    
    # Replenishment table
    if not top_recs.empty:
        disp = top_recs[["sku_id", "warehouse_name", "category", "current_qty",
                          "qty_to_order", "order_value", "urgency_score"]].copy()
        disp.columns = ["SKU", "Warehouse", "Category", "Current", "To Order", "Order Value ($)", "Urgency"]
        disp["Urgency"] = disp["Urgency"].round(0).astype(int)
        st.dataframe(disp, use_container_width=True, height=280,
                     column_config={"Order Value ($)": st.column_config.NumberColumn(format="$%.0f"),
                                    "Urgency": st.column_config.ProgressColumn(min_value=0, max_value=100)})

with tab4:
    st.markdown('<div class="section-header">ABC Analysis — SKU Classification</div>', unsafe_allow_html=True)
    
    c1, c2 = st.columns(2)
    
    with c1:
        abc_summary = inv.groupby("abc_class").agg(
            sku_count=("sku_id", "count"),
            total_value=("total_value", "sum"),
            avg_turnover=("turnover_rate", "mean"),
        ).reset_index()
        abc_summary["value_pct"] = abc_summary["total_value"] / abc_summary["total_value"].sum() * 100
        abc_summary["sku_pct"] = abc_summary["sku_count"] / abc_summary["sku_count"].sum() * 100
        
        fig_abc = go.Figure()
        fig_abc.add_trace(go.Bar(
            x=abc_summary["abc_class"], y=abc_summary["value_pct"],
            name="% Value", marker_color="#00D4AA",
            text=abc_summary["value_pct"].apply(lambda x: f"{x:.1f}%"),
            textposition="inside", textfont=dict(size=12, color="#0A1628"),
        ))
        fig_abc.add_trace(go.Bar(
            x=abc_summary["abc_class"], y=abc_summary["sku_pct"],
            name="% SKUs", marker_color="rgba(123,94,167,0.7)",
            text=abc_summary["sku_pct"].apply(lambda x: f"{x:.1f}%"),
            textposition="inside", textfont=dict(size=12, color="#E2E8F0"),
        ))
        fig_abc.update_layout(
            title="ABC: Value % vs SKU Count %", title_font=dict(size=13),
            paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="rgba(0,0,0,0)",
            font=dict(family="Space Grotesk", color="#8892A4"),
            legend=dict(orientation="h", y=1.05, bgcolor="rgba(0,0,0,0)"),
            margin=dict(l=0, r=0, t=40, b=0), height=300,
            barmode="group",
            xaxis=dict(showgrid=False),
            yaxis=dict(showgrid=False, ticksuffix="%"),
        )
        st.plotly_chart(fig_abc, use_container_width=True)
    
    with c2:
        # Treemap of top SKUs by value
        top_skus = inv.nlargest(50, "total_value")
        fig_tree = px.treemap(
            top_skus, path=["abc_class", "category", "sku_id"],
            values="total_value",
            color="fill_rate",
            color_continuous_scale=[[0, "#FF4757"], [0.5, "#FFB830"], [1, "#00D4AA"]],
            title="Top 50 SKUs by Value",
        )
        fig_tree.update_layout(
            paper_bgcolor="rgba(0,0,0,0)",
            font=dict(family="Space Grotesk", color="#E2E8F0"),
            margin=dict(l=0, r=0, t=40, b=0), height=300,
        )
        st.plotly_chart(fig_tree, use_container_width=True)
    
    # Turnover by category
    turnover = inv.groupby("category")["turnover_rate"].mean().sort_values(ascending=True).reset_index()
    fig_turn = px.bar(turnover, x="turnover_rate", y="category", orientation="h",
                      color="turnover_rate",
                      color_continuous_scale=[[0,"#FF4757"],[0.5,"#FFB830"],[1,"#00D4AA"]],
                      title="Average Inventory Turnover by Category (times/year)",
                      text=turnover["turnover_rate"].apply(lambda x: f"{x:.1f}x"))
    fig_turn.update_layout(
        paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="rgba(0,0,0,0)",
        font=dict(family="Space Grotesk", color="#8892A4"),
        margin=dict(l=0, r=0, t=40, b=0), height=280,
        showlegend=False, coloraxis_showscale=False,
        xaxis=dict(showgrid=False, showticklabels=False),
        yaxis=dict(showgrid=False),
    )
    fig_turn.update_traces(textposition="outside", textfont=dict(color="#E2E8F0", size=11))
    st.plotly_chart(fig_turn, use_container_width=True)
