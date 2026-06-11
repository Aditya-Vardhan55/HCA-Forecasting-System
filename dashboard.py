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

col1.metrics("Total Machines", inventory["total_machines"])
col2.metrics("Total Units Sold", inventory["total_units_sold"])
col3.metrics("Total Revenue", f"₹{inventory['total_revenue']:,.0f}")
col4.metrics("Urgent Restocks", restock["urgent_count"], delta=None)

st.divider()