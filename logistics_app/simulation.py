"""
Logistics & Supply Chain Simulation Engine
Generates realistic correlated data for the entire supply chain
"""
import numpy as np
import pandas as pd
from datetime import datetime, timedelta
import random
import hashlib

# ─── Configuration ─────────────────────────────────────────────────────────────
CONFIG = {
    "NUM_WAREHOUSES": 5,
    "NUM_TRUCKS": 50,
    "NUM_SUPPLIERS": 20,
    "SKU_COUNT": 200,
    "NUM_CUSTOMERS": 100,
    "NUM_CARRIERS": 8,
    "REGIONS": ["Northeast", "Southeast", "Midwest", "Southwest", "West"],
}

WAREHOUSE_DATA = [
    {"id": "WH-001", "name": "Chicago Hub", "lat": 41.8781, "lon": -87.6298, "region": "Midwest", "capacity": 50000},
    {"id": "WH-002", "name": "Atlanta DC", "lat": 33.7490, "lon": -84.3880, "region": "Southeast", "capacity": 35000},
    {"id": "WH-003", "name": "Dallas Fort", "lat": 32.7767, "lon": -96.7970, "region": "Southwest", "capacity": 42000},
    {"id": "WH-004", "name": "New York Hub", "lat": 40.7128, "lon": -74.0060, "region": "Northeast", "capacity": 38000},
    {"id": "WH-005", "name": "LA Gateway", "lat": 34.0522, "lon": -118.2437, "region": "West", "capacity": 55000},
]

CARRIER_DATA = [
    {"id": "C001", "name": "Swift Logistics", "ontime_pct": 0.94, "avg_cost_mile": 2.85, "capacity": "High"},
    {"id": "C002", "name": "Eagle Transport", "ontime_pct": 0.89, "avg_cost_mile": 2.45, "capacity": "Medium"},
    {"id": "C003", "name": "Apex Freight", "ontime_pct": 0.97, "avg_cost_mile": 3.20, "capacity": "High"},
    {"id": "C004", "name": "Horizon Haulers", "ontime_pct": 0.82, "avg_cost_mile": 2.10, "capacity": "Low"},
    {"id": "C005", "name": "Titan Shipping", "ontime_pct": 0.91, "avg_cost_mile": 2.70, "capacity": "Medium"},
    {"id": "C006", "name": "BlueLine Carriers", "ontime_pct": 0.86, "avg_cost_mile": 2.30, "capacity": "Medium"},
    {"id": "C007", "name": "Meridian Express", "ontime_pct": 0.95, "avg_cost_mile": 3.05, "capacity": "High"},
    {"id": "C008", "name": "Coastal Connect", "ontime_pct": 0.88, "avg_cost_mile": 2.55, "capacity": "Medium"},
]

# ─── Seed for reproducibility ───────────────────────────────────────────────────
def get_seed(date_range_key: str) -> int:
    return int(hashlib.md5(date_range_key.encode()).hexdigest(), 16) % (2**31)


# ─── Demand & Seasonality ───────────────────────────────────────────────────────
def seasonal_multiplier(date: pd.Timestamp) -> float:
    """Returns demand multiplier based on month and day of week."""
    month_factors = {1: 0.8, 2: 0.75, 3: 0.9, 4: 1.0, 5: 1.05,
                     6: 1.1, 7: 1.05, 8: 1.0, 9: 1.1, 10: 1.15,
                     11: 1.3, 12: 1.4}
    dow_factors = {0: 1.1, 1: 1.2, 2: 1.15, 3: 1.0, 4: 0.95, 5: 0.7, 6: 0.65}
    return month_factors.get(date.month, 1.0) * dow_factors.get(date.dayofweek, 1.0)


# ─── Shipment Generator ─────────────────────────────────────────────────────────
def generate_shipments(start_date: datetime, end_date: datetime, seed: int = 42) -> pd.DataFrame:
    np.random.seed(seed)
    random.seed(seed)
    
    dates = pd.date_range(start_date, end_date, freq="h")
    records = []
    shipment_id = 1000

    for dt in dates[::4]:  # Every 4 hours
        n_shipments = np.random.poisson(3 * seasonal_multiplier(dt))
        for _ in range(n_shipments):
            origin_wh = random.choice(WAREHOUSE_DATA)
            dest_wh = random.choice([w for w in WAREHOUSE_DATA if w["id"] != origin_wh["id"]])
            carrier = random.choice(CARRIER_DATA)
            
            distance_km = np.random.uniform(300, 2500)
            base_transit_hours = distance_km / 80  # ~80 km/h average
            
            # Weather impact
            weather_delay = np.random.exponential(0.5) if np.random.random() < 0.2 else 0
            
            # Carrier reliability impact
            if np.random.random() > carrier["ontime_pct"]:
                delay_hours = np.random.exponential(4)
            else:
                delay_hours = max(0, np.random.normal(0, 0.5))
            
            planned_departure = dt
            actual_departure = dt + timedelta(hours=max(0, np.random.normal(0, 0.3)))
            planned_arrival = planned_departure + timedelta(hours=base_transit_hours)
            actual_arrival = actual_departure + timedelta(hours=base_transit_hours + delay_hours + weather_delay)
            
            status_choices = ["Delivered", "In Transit", "Loading", "Delayed", "Scheduled"]
            if planned_arrival < datetime.now():
                if delay_hours > 2:
                    status = "Delayed"
                else:
                    status = "Delivered"
            elif planned_departure < datetime.now():
                status = "In Transit"
            else:
                status = "Scheduled"
            
            weight_kg = np.random.lognormal(7, 0.8)  # ~1000-30000 kg range
            cost = distance_km * carrier["avg_cost_mile"] * (weight_kg / 10000)
            
            # Current location (if in transit)
            if status == "In Transit":
                elapsed = (datetime.now() - actual_departure.to_pydatetime()).total_seconds() / 3600
                total_hours = (actual_arrival - actual_departure).total_seconds() / 3600
                progress = min(1.0, elapsed / max(total_hours, 0.1))
                cur_lat = origin_wh["lat"] + (dest_wh["lat"] - origin_wh["lat"]) * progress
                cur_lon = origin_wh["lon"] + (dest_wh["lon"] - origin_wh["lon"]) * progress
            else:
                cur_lat = dest_wh["lat"] if status == "Delivered" else origin_wh["lat"]
                cur_lon = dest_wh["lon"] if status == "Delivered" else origin_wh["lon"]

            records.append({
                "shipment_id": f"SHP-{shipment_id:05d}",
                "origin_id": origin_wh["id"],
                "origin_name": origin_wh["name"],
                "origin_lat": origin_wh["lat"],
                "origin_lon": origin_wh["lon"],
                "dest_id": dest_wh["id"],
                "dest_name": dest_wh["name"],
                "dest_lat": dest_wh["lat"],
                "dest_lon": dest_wh["lon"],
                "carrier_id": carrier["id"],
                "carrier_name": carrier["name"],
                "status": status,
                "planned_departure": planned_departure,
                "actual_departure": actual_departure,
                "planned_arrival": planned_arrival,
                "actual_arrival": actual_arrival,
                "delay_hours": round(delay_hours + weather_delay, 2),
                "distance_km": round(distance_km, 1),
                "weight_kg": round(weight_kg, 1),
                "cost_usd": round(cost, 2),
                "on_time": delay_hours < 1.0,
                "weather_impacted": weather_delay > 0,
                "cur_lat": round(cur_lat, 4),
                "cur_lon": round(cur_lon, 4),
                "region": origin_wh["region"],
            })
            shipment_id += 1

    df = pd.DataFrame(records)
    if not df.empty:
        df["planned_departure"] = pd.to_datetime(df["planned_departure"])
        df["planned_arrival"] = pd.to_datetime(df["planned_arrival"])
        df["actual_arrival"] = pd.to_datetime(df["actual_arrival"])
    return df


# ─── Inventory Generator ────────────────────────────────────────────────────────
def generate_inventory(seed: int = 42) -> pd.DataFrame:
    np.random.seed(seed)
    
    categories = ["Electronics", "Apparel", "Food & Bev", "Industrial", "Healthcare", "Auto Parts"]
    records = []
    
    for wh in WAREHOUSE_DATA:
        for sku_num in range(1, CONFIG["SKU_COUNT"] + 1):
            category = categories[sku_num % len(categories)]
            # Zipf distribution for popularity (few SKUs drive most volume)
            popularity = 1.0 / (sku_num ** 0.8)
            
            max_qty = int(np.random.lognormal(6, 1) * popularity * wh["capacity"] / 100000)
            safety_stock = max(10, int(max_qty * 0.2))
            reorder_point = max(20, int(max_qty * 0.35))
            current_qty = max(0, int(np.random.uniform(0, max_qty)))
            
            days_of_supply = current_qty / max(1, max_qty * 0.05)  # assuming 5% daily consumption
            
            stockout_risk = "Critical" if current_qty < safety_stock else \
                           "High" if current_qty < reorder_point else \
                           "Medium" if current_qty < reorder_point * 1.5 else "Low"
            
            unit_cost = np.random.lognormal(3, 1.2)
            
            records.append({
                "warehouse_id": wh["id"],
                "warehouse_name": wh["name"],
                "sku_id": f"SKU-{sku_num:04d}",
                "category": category,
                "current_qty": current_qty,
                "safety_stock": safety_stock,
                "reorder_point": reorder_point,
                "max_qty": max_qty,
                "days_of_supply": round(days_of_supply, 1),
                "stockout_risk": stockout_risk,
                "unit_cost": round(unit_cost, 2),
                "total_value": round(current_qty * unit_cost, 2),
                "fill_rate": min(1.0, current_qty / max(reorder_point, 1)),
                "turnover_rate": round(np.random.uniform(4, 24), 1),
                "abc_class": "A" if sku_num <= CONFIG["SKU_COUNT"] * 0.2 else \
                             "B" if sku_num <= CONFIG["SKU_COUNT"] * 0.5 else "C",
            })
    
    return pd.DataFrame(records)


# ─── Order Generator ────────────────────────────────────────────────────────────
def generate_orders(start_date: datetime, end_date: datetime, seed: int = 42) -> pd.DataFrame:
    np.random.seed(seed)
    
    priorities = ["Critical", "High", "Medium", "Low"]
    statuses = ["Pending", "Processing", "Shipped", "Delivered", "Cancelled"]
    
    records = []
    order_id = 5000
    
    dates = pd.date_range(start_date, end_date, freq="D")
    
    for dt in dates:
        n_orders = int(50 * seasonal_multiplier(dt) * np.random.lognormal(0, 0.3))
        for _ in range(n_orders):
            wh = random.choice(WAREHOUSE_DATA)
            priority = np.random.choice(priorities, p=[0.05, 0.20, 0.50, 0.25])
            
            order_date = dt
            due_date = order_date + timedelta(days=int(np.random.choice([1, 2, 3, 5, 7], p=[0.1, 0.2, 0.3, 0.25, 0.15])))
            
            if due_date.date() < datetime.now().date():
                status = np.random.choice(["Delivered", "Cancelled"], p=[0.92, 0.08])
            elif order_date.date() < datetime.now().date():
                status = np.random.choice(["Shipped", "Processing", "Pending"], p=[0.6, 0.3, 0.1])
            else:
                status = "Pending"
            
            items_count = np.random.randint(1, 15)
            order_value = items_count * np.random.lognormal(4, 1)
            
            records.append({
                "order_id": f"ORD-{order_id:06d}",
                "warehouse_id": wh["id"],
                "warehouse_name": wh["name"],
                "order_date": order_date,
                "due_date": due_date,
                "priority": priority,
                "status": status,
                "items_count": items_count,
                "order_value": round(order_value, 2),
                "region": wh["region"],
                "on_time": status == "Delivered" and np.random.random() < 0.93,
            })
            order_id += 1
    
    return pd.DataFrame(records)


# ─── Carrier Performance ────────────────────────────────────────────────────────
def generate_carrier_performance(start_date: datetime, end_date: datetime, seed: int = 42) -> pd.DataFrame:
    np.random.seed(seed)
    records = []
    
    dates = pd.date_range(start_date, end_date, freq="W")
    
    for carrier in CARRIER_DATA:
        for dt in dates:
            noise = np.random.normal(0, 0.03)
            volume = int(np.random.lognormal(4, 0.5))
            records.append({
                "carrier_id": carrier["id"],
                "carrier_name": carrier["name"],
                "week": dt,
                "on_time_pct": min(1.0, max(0.5, carrier["ontime_pct"] + noise)),
                "avg_cost_mile": carrier["avg_cost_mile"] * np.random.uniform(0.9, 1.1),
                "volume_shipments": volume,
                "damage_rate": max(0, np.random.uniform(0.005, 0.03)),
                "capacity_utilization": np.random.uniform(0.65, 0.98),
                "customer_satisfaction": min(5, max(1, np.random.normal(4.2, 0.4))),
                "capacity": carrier["capacity"],
            })
    
    return pd.DataFrame(records)


# ─── KPI Summary ────────────────────────────────────────────────────────────────
def compute_kpis(shipments_df: pd.DataFrame, inventory_df: pd.DataFrame, orders_df: pd.DataFrame) -> dict:
    delivered = shipments_df[shipments_df["status"] == "Delivered"]
    on_time_pct = delivered["on_time"].mean() if not delivered.empty else 0.0
    
    total_inventory_value = inventory_df["total_value"].sum()
    avg_days_supply = inventory_df["days_of_supply"].mean()
    stockout_count = len(inventory_df[inventory_df["stockout_risk"] == "Critical"])
    
    fill_rate = inventory_df["fill_rate"].mean()
    
    completed_orders = orders_df[orders_df["status"].isin(["Delivered", "Shipped"])]
    avg_order_value = completed_orders["order_value"].mean() if not completed_orders.empty else 0
    
    total_freight_cost = shipments_df["cost_usd"].sum()
    avg_cost_per_shipment = shipments_df["cost_usd"].mean() if not shipments_df.empty else 0
    
    delayed = len(shipments_df[shipments_df["delay_hours"] > 2])
    total = len(shipments_df)
    
    # Inventory turnover
    avg_turnover = inventory_df["turnover_rate"].mean()
    
    return {
        "on_time_delivery": round(on_time_pct * 100, 1),
        "fill_rate": round(fill_rate * 100, 1),
        "total_inventory_value": round(total_inventory_value, 0),
        "avg_days_supply": round(avg_days_supply, 1),
        "stockout_risks": stockout_count,
        "avg_order_value": round(avg_order_value, 2),
        "total_freight_cost": round(total_freight_cost, 0),
        "avg_cost_per_shipment": round(avg_cost_per_shipment, 2),
        "delay_rate": round((delayed / max(total, 1)) * 100, 1),
        "inventory_turnover": round(avg_turnover, 1),
        "total_shipments": total,
        "active_shipments": len(shipments_df[shipments_df["status"] == "In Transit"]),
        "total_orders": len(orders_df),
        "cancelled_orders": len(orders_df[orders_df["status"] == "Cancelled"]),
    }


# ─── AI Recommendations ─────────────────────────────────────────────────────────
def generate_ai_recommendations(inventory_df: pd.DataFrame, shipments_df: pd.DataFrame) -> list:
    recs = []
    
    # Stockout risks
    critical = inventory_df[inventory_df["stockout_risk"] == "Critical"]
    if len(critical) > 0:
        top_wh = critical.groupby("warehouse_name").size().idxmax()
        recs.append({
            "type": "alert",
            "priority": "Critical",
            "title": f"Stockout Risk at {top_wh}",
            "description": f"{len(critical)} SKUs below safety stock across all warehouses. Immediate replenishment recommended.",
            "impact": f"${critical['unit_cost'].sum() * 50:,.0f} potential lost revenue",
            "confidence": 0.94,
            "action": "Generate Purchase Orders",
        })
    
    # Carrier performance
    delay_by_carrier = shipments_df.groupby("carrier_name")["delay_hours"].mean()
    worst_carrier = delay_by_carrier.idxmax() if not delay_by_carrier.empty else None
    if worst_carrier and delay_by_carrier[worst_carrier] > 3:
        recs.append({
            "type": "optimization",
            "priority": "High",
            "title": f"Carrier Performance Alert: {worst_carrier}",
            "description": f"Average delay of {delay_by_carrier[worst_carrier]:.1f}h detected. Consider shifting volume to higher-performing carriers.",
            "impact": "Estimated 12% improvement in on-time delivery",
            "confidence": 0.87,
            "action": "Review Carrier Contracts",
        })
    
    # Inventory imbalance
    wh_values = inventory_df.groupby("warehouse_name")["total_value"].sum()
    if wh_values.std() / wh_values.mean() > 0.4:
        recs.append({
            "type": "rebalance",
            "priority": "Medium",
            "title": "Inventory Imbalance Detected",
            "description": "Significant inventory disparity across warehouses. Cross-docking opportunity identified.",
            "impact": "Reduce carrying costs by ~8%",
            "confidence": 0.79,
            "action": "Plan Lateral Transfer",
        })
    
    # Weather impact
    weather_affected = shipments_df[shipments_df["weather_impacted"] == True]
    if len(weather_affected) > 5:
        recs.append({
            "type": "risk",
            "priority": "Medium",
            "title": "Weather Disruptions Affecting Routes",
            "description": f"{len(weather_affected)} shipments weather-impacted. Alternate routing available via southern corridor.",
            "impact": "Avoid 6-8h average delays",
            "confidence": 0.82,
            "action": "Activate Alternate Routes",
        })
    
    # Demand spike
    recs.append({
        "type": "forecast",
        "priority": "Low",
        "title": "Demand Spike Forecast: Next 2 Weeks",
        "description": "ML model predicts 23% demand increase for Electronics category. Pre-position inventory to Northeast region.",
        "impact": "Capture $340K additional revenue",
        "confidence": 0.76,
        "action": "Adjust Safety Stock Levels",
    })
    
    return recs


# ─── Demand Forecast ────────────────────────────────────────────────────────────
def generate_demand_forecast(start_date: datetime, end_date: datetime, seed: int = 42) -> pd.DataFrame:
    np.random.seed(seed)
    dates = pd.date_range(start_date, end_date + timedelta(days=14), freq="D")
    records = []
    
    base_demand = 1000
    for i, dt in enumerate(dates):
        seasonal = seasonal_multiplier(dt)
        trend = 1 + (i / len(dates)) * 0.15  # 15% growth trend
        actual = base_demand * seasonal * trend * np.random.lognormal(0, 0.1)
        forecast = actual * np.random.lognormal(0, 0.05)
        
        records.append({
            "date": dt,
            "actual": round(actual) if dt <= pd.Timestamp(end_date) else None,
            "forecast": round(forecast),
            "lower_bound": round(forecast * 0.85),
            "upper_bound": round(forecast * 1.15),
            "is_future": dt > pd.Timestamp(end_date),
        })
    
    return pd.DataFrame(records)


# ─── Carbon Emissions ───────────────────────────────────────────────────────────
def compute_emissions(shipments_df: pd.DataFrame) -> pd.DataFrame:
    """Estimate CO2 emissions: ~0.1 kg CO2 per km per tonne"""
    df = shipments_df.copy()
    df["tonnes"] = df["weight_kg"] / 1000
    df["co2_kg"] = df["distance_km"] * df["tonnes"] * 0.1
    df["co2_optimized"] = df["co2_kg"] * 0.78  # 22% savings from route optimization
    return df[["shipment_id", "carrier_name", "distance_km", "co2_kg", "co2_optimized", "planned_departure"]].copy()
