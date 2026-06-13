import streamlit as st
import requests

API_BASE = "http://localhost:8000/api"

st.set_page_config(
    page_title="HCA Dashboard",
    page_icon="🏭",
    layout="wide"
)

st.title("🏭 Hari Chand Anand & Co.")
st.caption("Inventory Forecasting & Management System")

# Fetch Data

@st.cache_data(ttl=300)     # Cache for 5 min
def fetch_inventory():
    return requests.get(f"{API_BASE}/inventory/summary").json()

@st.cache_data(ttl=300)
def fetch_restock():
    return requests.get(f"{API_BASE}/recommend/restock").json()

@st.cache_data(ttl=300)
def fetch_forecast(machine_id, months=3):
    return requests.get(f"{API_BASE}/forecast/{machine_id}?months={months}").json()


# Top Metrics

inventory = fetch_inventory()
restock = fetch_restock()

col1, col2, col3, col4 = st.columns(4)

col1.metric("Total Machines", inventory["total_machines"])
col2.metric("Total Units Sold", inventory["total_units_sold"])
col3.metric("Total Revenue", f"₹{inventory['total_revenue']:,.0f}")
col4.metric("Urgent Restocks", restock["urgent_count"], delta=None)

st.divider()

# ─────── LLM Summary ────────────────────────────────

from app.services.llm_service import get_inventory_summary as get_llm_summary

with st.spinner("Generating inventory summary..."):
    llm_summary = get_llm_summary(inventory, restock)

st.info(f"🤖 **Daily Summary:** {llm_summary}")
st.divider()


# ─────── Inventory Alerts ──────────────────────────

st.subheader("🚨 INVENTORY ALERTS")

recommendations = restock["recommendations"]

if not recommendations:
    st.success("All machines are sufficiently stocked.")
else:
    for r in recommendations:
        color = "🔴" if r["priority"] == "urgent" else "🟡" if r["priority"] == "normal" else "🟢"
        with st.expander(f"{color} {r['machine_name']} - {r['priority'].upper()} | Stock: {r['current_stock']} | Restock: {r['restock_qty']} units"):
            col1, col2, col3 = st.columns(3)
            col1.metric("Current Stock", r["current_stock"])
            col2.metric("Predicted Next Month", r["predicted_demand_next_month"])
            col3.metric("Recommend Restock", r["restock_qty"])
            
st.divider()

# ─────── Sales Performance ────────────────────────────────

st.subheader("📊 Sales Performance")

machines = inventory["machines"]

import pandas as pd
import plotly.express as px

df = pd.DataFrame(machines)

col1, col2 = st.columns(2)

with col1:
    fig = px.bar(
        df.head(10),
        x="total_sold",
        y="name",
        orientation="h",
        title="Top 10 Machines by Units Sold",
        color="velocity",
        color_discrete_map={"high": "#2ecc71", "medium": "#f39c12", "low": "#e74c3c"},
        labels={"total_sold": "Units Sold", "name": "Machine"}
    )
    fig.update_layout(yaxis={"categoryorder": "total ascending"})
    st.plotly_chart(fig, use_container_width=True)
    
with col2:
    fig2 = px.pie(
        df,
        names="category",
        values="total_sold",
        title="Sales by Category"
    )
    st.plotly_chart(fig2, use_container_width=True)

st.divider()

# ─── Demand Forecast ─────────────────────────

st.subheader("📈 Demand Forecast")

machine_options = {m["name"]: m["machine_id"] for m in machines}
selected_name   = st.selectbox("Select a machine", list(machine_options.keys()))
selected_id     = machine_options[selected_name]
months_ahead    = st.slider("Forecast horizon (months)", min_value=1, max_value=12, value=3)

forecast_data = fetch_forecast(selected_id, months_ahead)

if forecast_data and forecast_data["forecast"]:
    import plotly.graph_objects as go
    
    months  = [f["month"]          for f in forecast_data["forecast"]]
    pred    = [f["predicted_units"] for f in forecast_data["forecast"]]
    lower   = [f["lower"]           for f in forecast_data["forecast"]]
    upper   = [f["upper"]           for f in forecast_data["forecast"]]
    
    fig = go.Figure()
    
    fig.add_trace(go.Scatter(
        x=months + months[::-1],
        y=upper + lower[::-1],
        fill="toself",
        fillcolor="rgba(46, 117, 182, 0.15)",
        line=dict(color="rgba(255,255,255,0)"),
        name="Confidence Interval"
    ))
    
    fig.add_trace(go.Scatter(
        x=months, y=pred,
        mode="lines+markers",
        name="Predicted Units",
        line=dict(color="#2E75B6", width=3),
        marker=dict(size=8)
    ))
    
    fig.update_layout(
        title=f"Forecast - {selected_name}",
        xaxis_title="Month",
        yaxis_title="Predicted Units",
        hovermode="x unified"
    )
    
    st.plotly_chart(fig, use_container_width=True)
    st.caption(f"Model: '{forecast_data['model_version']}'")
else:
    st.warning("No forecast data available for this machine.")