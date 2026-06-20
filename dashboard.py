import streamlit as st
import requests
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import joblib
import numpy as np
import os

# ───── Page Config ──────────────────────────────

st.set_page_config(
    page_title="HCA Dashboard",
    page_icon="assets/hca_logo.png",
    layout="wide",
    initial_sidebar_state="expanded"
)

# ──── Brand Colors ──────────────────────────────

HCA_CRIMSON = "#8B1A1A"
HCA_LIGHT   = "#F5F0F0"
HCA_DARK    = "#1A1A1A"

# ───── Mode Selection (first-time landing) ────────────────────────

if "app_mode" not in st.session_state:
    st.session_state["app_mode"] = None
    
if st.session_state["app_mode"] is None:
        
    st.image("assets/hca_logo.png", width=250)
    st.title("Welcome to HCA Forecasting System")
    st.markdown("Choose how you'd like to use this dashboard:")
    
    col1, col2 = st.columns(2)
    
    with col1:
        st.subheader("📊 Demo Mode")
        st.write("Explore the system with realistic synthetic sales data - fully working, great for testing and review.")
        if st.button("Use Demo Mode", use_container_width=True):
            st.session_state["app_mode"] = "demo"
            st.rerun()
            
    with col2:
        st.subheader("📁 Real Data Mode")
        st.write("Upload your actual HCA sales data to get real forecasts and recommendations.")
        if st.button("Use Real Data Mode", use_container_width=True):
            st.session_state["app_mode"] = "real"
            st.rerun()
            
    st.stop()       # Stops execution here - nothing below renders until a choice is made
        
# ────── Real Data Mode - show warning once ────────────────────────

if st.session_state["app_mode"] == "real" and "real_mode_warned" not in st.session_state:
    st.warning("""
    ⚠️ **Before you upload real data:**
    
    - For the ML model to give reliable forecasts, we recommend at least **100+ sales records** across your machines.
    - If you upload fewer rows, the system will still work - but it'll automatically use a **statistical fallback** instead of the trained ML model.
    - You can always upload more data later and retrain - nothing is lost.
    """)
    if st.button("I understand, continue"):
        st.session_state["real_mode_warned"] = True
        st.rerun()
    st.stop()
    
# ────── Real Data Gate - redtrict navigation until data exists ────────────────────────
    
if st.session_state["app_mode"] == "real":
    from app.core.database import SessionLocal, SaleRecord
    db = SessionLocal()
    real_data_count = db.query(SaleRecord).filter(SaleRecord.is_synthetic == False).count()
    db.close()
    st.session_state["has_real_data"] = real_data_count > 0
else:
    st.session_state["has_real_data"] = True        # Demo mode - always unlocked
                

# ────── Custom CSS ──────────────────────────────

st.markdown(f"""
<style>
    /* Sidebar */
    [data-testid="stSidebar"] {{
        background-color: {HCA_CRIMSON}
    }}
    [data-testid="stSidebar"] * {{
        color: white !important;
    }}
    [data-testid="stSidebar"] .stRadio label {{
        color: white !important;
        font-size: 16px;
    }}
    
    /* Metric cards */
    [data-testid="metric-container"] {{
        background-color: {HCA_LIGHT};
        border-left: 4px solid {HCA_CRIMSON};
        border-radius: 8px;
        padding: 12px;
    }}
    
    /* Headers */
    h1, h2, h3 {{
        color: {HCA_DARK};
    }}
    
    /* Footer */
    .footer {{
        text-align: center;
        color: #888888;
        font-size: 12px;
        padding: 20px;
        border-top: 1px solid #EEEEEE;
        margin-top:40px;
    }}
    
    /* Info Box */
    .stAlert {{
        border-left: 4px solid {HCA_CRIMSON} !important;
    }}
</style>
""", unsafe_allow_html=True)

API_BASE = os.getenv("API_BASE", "http://localhost:8000/api")

# ────── Sidebar ──────────────────────────────

with st.sidebar:
    st.image("assets/hca_logo.png", width=200)
    st.markdown("---")
    st.markdown("### Navigation")
    nav_options = [
        "📊 Overview",
        "🚨 Alerts",
        "📈 Sales Performance",
        "🔮 Demand Forecast",
        "⭐ Feature Importance",
        "📥 Upload Data",
    ]
    
    if not st.session_state["has_real_data"]:
        st.warning("🔒 Upload data to unlock all features")
        page = "📥 Upload Data"     # Force this page
        st.radio("", nav_options, index=nav_options.index("📥 Upload Data"), disabled=True)
    else:
        page = st.radio("", nav_options)
        
    st.markdown("---")
    st.caption("Forecasting & Inventory System")
    st.caption("Powered by HCA x AI")


# ───── Fetch Data ────────────────────────────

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

inventory   = fetch_inventory()
restock     = fetch_restock()
machines    = inventory["machines"]
df          = pd.DataFrame(machines)

# ─────── Pages ────────────────────────────

if page == "📊 Overview":
    st.title("📊 Overview")
    
    from app.services.llm_service import get_inventory_summary as get_llm_summary
    with st.spinner("Loading AI summary..."):
        llm_summary = get_llm_summary(inventory, restock)
    st.info(f"🤖 **Daily Intelligence:** {llm_summary}")
    
    st.markdown("---")
    col1, col2, col3, col4 = st.columns(4)

    col1.metric("Total Machines", inventory["total_machines"])
    col2.metric("Total Units Sold", inventory["total_units_sold"])
    col3.metric("Total Revenue", f"₹{inventory['total_revenue']:,.0f}")
    col4.metric("Urgent Restocks", restock["urgent_count"])
    
    
elif page == "🚨 Alerts":
    st.title("🚨 INVENTORY ALERTS")

    recommendations = restock["recommendations"]
    if not recommendations:
        st.success("✅ All machines are sufficiently stocked.")
    else:
        urgent = [r for r in recommendations if r["priority"] == "urgent"]
        normal = [r for r in recommendations if r["priority"] == "normal"]
        low    = [r for r in recommendations if r["priority"] == "low"]
        
        for section, items, emoji in [
            ("Urgent", urgent, "🔴"),
            ("Normal", normal, "🟡"),
            ("Low", low, "🟢")
        ]:
            if items:
                st.subheader(f"{emoji} {section} Priority")
                for r in items:
                    with st.expander(f"{r['machine_name']} - Stock: {r['current_stock']} | Restock: {r['restock_qty']} units"):
                        col1, col2, col3 = st.columns(3)
                        col1.metric("Current Stock",        r["current_stock"])
                        col2.metric("Predicted Next Month", r["predicted_demand_next_month"])
                        col3.metric("Recommend Restock",    r["restock_qty"])
                        st.caption(f"Category: {r['category']} | Brand: {r['brand']}")
        
        
elif page == "📈 Sales Performance":
    st.title("📈 Sales Performance")

    col1, col2 = st.columns(2)

    with col1:
        fig = px.bar(
            df.head(10),
            x="total_sold",
            y="name",
            orientation="h",
            title="Top 10 Machines by Units Sold",
            color="velocity",
            color_discrete_map={
                "high": HCA_CRIMSON,
                "medium": "#C97B7B",
                "low": "#E8C4C4"
                },
            labels={"total_sold": "Units Sold", "name": "Machine"}
        )
        fig.update_layout(yaxis={"categoryorder": "total ascending"})
        st.plotly_chart(fig, use_container_width=True)
        
    with col2:
        fig2 = px.pie(
            df,
            names="category",
            values="total_sold",
            title="Sales by Category",
            color_discrete_sequence=px.colors.sequential.Reds_r
        )
        st.plotly_chart(fig2, use_container_width=True)
        
    st.markdown("---")
    
    fig3 = px.bar(
        df, x="brand", y="revenue_inr",
        title="Revenue by Brand",
        color="brand",
        color_discrete_sequence=[HCA_CRIMSON, "#C97B7B", "#8B4444", "#E8C4C4"],
        labels={"revenue_inr": "Revenue (₹)", "brand": "Brand"}
    )
    st.plotly_chart(fig3, use_container_width=True)


elif page == "🔮 Demand Forecast":
    st.title("🔮 Demand Forecast")
    
    machine_options = {m["name"]: m["machine_id"] for m in machines}
    selected_name   = st.selectbox("Select a machine", list(machine_options.keys()))
    selected_id     = machine_options[selected_name]
    months_ahead    = st.slider("Forecast horizon (months)", 1, 12, 3)

    forecast_data = fetch_forecast(selected_id, months_ahead)

    if forecast_data and forecast_data["forecast"]:
        
        months_list = [f["month"]          for f in forecast_data["forecast"]]
        pred    = [f["predicted_units"] for f in forecast_data["forecast"]]
        lower   = [f["lower"]           for f in forecast_data["forecast"]]
        upper   = [f["upper"]           for f in forecast_data["forecast"]]
        
        fig = go.Figure()
        
        fig.add_trace(go.Scatter(
            x=months_list + months_list[::-1],
            y=upper + lower[::-1],
            fill="toself",
            fillcolor="rgba(139, 26, 26, 0.15)",
            line=dict(color="rgba(255,255,255,0)"),
            name="Confidence Interval"
        ))
        
        fig.add_trace(go.Scatter(
            x=months_list, y=pred,
            mode="lines+markers",
            name="Predicted Units",
            line=dict(color=HCA_CRIMSON, width=3),
            marker=dict(size=8)
        ))
        
        fig.update_layout(
            title=f"Forecast - {selected_name}",
            xaxis_title="Month",
            yaxis_title="Predicted Units",
            hovermode="x unified",
            plot_bgcolor="white",
            # paper_bgcolor="white"
        )
        
        st.plotly_chart(fig, use_container_width=True)
        st.caption(f"Model: '{forecast_data['model_version']}'")
        

elif page == "⭐ Feature Importance":
    st.title("⭐ Feature Importance")
    st.markdown("Which factors most influence sales predictions in our Random Forest model.")
    
    try:
        model = joblib.load("models/hca_forecast_model.pkl")
        features = ["Month", "Quarter", "Category", "Brand", "Last Month Sales", "3-Month Avg", "6-Month Avg"]
        importance = model.feature_importances_
        
        fig = px.bar(
            x=importance,
            y=features,
            orientation="h",
            title="Feature Importance - Random Forest",
            labels={"x": "Importance Score", "y": "Feature"},
            color=importance,
            color_continuous_scale=["#E8C4C4", HCA_CRIMSON]
        )
        fig.update_layout(yaxis={"categoryorder": "total ascending"}, coloraxis_showscale=False)
        st.plotly_chart(fig, use_container_width=True)
        
        st.markdown("---")
        st.subheader("What this means")
        top_feature = features[np.argmax(importance)]
        st.write(f"**{top_feature}** is the strongest predictor of sales demand for HCA's machines.")
        st.write("Higher importance = the model relies on this feature more when making predictions.")
        
    except Exception as e:
        st.error(f"Model not found. Run 'python train_model.py' first. ({e})")
        
elif page == "📥 Upload Data":
    st.title("📥 Upload Real Sales Data")
    
    if "import_success_msg" in st.session_state:
        st.success(st.session_state["import_success_msg"])
        del st.session_state["import_success_msg"]
    
    from app.services.upload_service import (
        read_uploaded_file, get_columns, suggest_mapping_basic,
        check_required_mapping, validate_and_prepare, import_valid_rows,
        REQUIRED_FIELDS, OPTIONAL_FIELDS
    )
    from app.core.database import SessionLocal
    
    uploaded_file = st.file_uploader("Upload CSV or Excel file", type=["csv", "xlsx", "xls"])
    
    with st.expander("⚠️ Danger Zone - Clear Synthetic Data"):
        st.warning("This permanently deletes all synthetic/demo sales data. Real uploaded data is NOT affected. Recommended if you want to avoid modeling your system with synthetic data.")
        confirm = st.checkbox("I understand this cannot be undone")
        if confirm and st.button("🗑️ Clear Synthetic Data"):
            db = SessionLocal()
            from app.services.upload_service import clear_synthetic_data
            deleted = clear_synthetic_data(db)
            db.close()
            st.cache_data.clear()
            st.success(f"Deleted {deleted} synthetic rows.")
            st.rerun()
    
    if uploaded_file:
        df = read_uploaded_file(uploaded_file.read(), uploaded_file.name)
        st.success(f"File loaded - {len(df)} rows, {len(df.columns)} columns")
        st.dataframe(df.head(5))
        
        mapping_mode = st.radio("How should we map your columns?", ["AI Auto-Map", "Manual Map"])
        
        columns = get_columns(df)
        
        if mapping_mode == "AI Auto-Map":
            mapping = suggest_mapping_basic(columns)
            st.write("Suggested mapping (edit if needed):")
        else:
            mapping = {field: None for field in REQUIRED_FIELDS + OPTIONAL_FIELDS}
            st.write("Map each field manually:")
            
        final_mapping = {}
        for field in REQUIRED_FIELDS + OPTIONAL_FIELDS:
            options = ["-- None --"] + columns
            default = mapping.get(field) if mapping.get(field) in columns else "-- None --"
            choice = st.selectbox(
                f"{field} {'(required)' if field in REQUIRED_FIELDS else '(optional)'}",
                options,
                index=options.index(default)
            )
            final_mapping[field] = None if choice == "-- None --" else choice
            
        if st.button("Validate & Preview"):
            missing = check_required_mapping(final_mapping)
            if missing:
                st.error(f"Missing required mapping for: {', '.join(missing)}")
            else:
                db = SessionLocal()
                result = validate_and_prepare(db, df, final_mapping)
                db.close()
                
                st.session_state["upload_result"] = result
                st.session_state["upload_mapping"] = final_mapping
                
        if "upload_result" in st.session_state:
            result = st.session_state["upload_result"]
            c1, c2, c3 = st.columns(3)
            c1.metric("Total Rows", result["summary"]["total_rows"])
            c2.metric("Valid Rows", result["summary"]["valid_count"])
            c3.metric("Rejected Rows", result["summary"]["rejected_count"])
            
            if result["rejected_rows"]:
                with st.expander(f"⚠️ {len(result['rejected_rows'])} rows rejected - view reasons"):
                    st.dataframe(pd.DataFrame(result["rejected_rows"]))
                    
            if result["summary"]["valid_count"] > 0:
                if st.button("✅ Import Valid Rows"):
                    db = SessionLocal()
                    count = import_valid_rows(db, result["valid_rows"])
                    db.close()
                    
                    st.cache_data.clear()
                    
                    st.session_state["has_real_data"] = True
                    st.session_state["import_success_msg"] = f"✅ Data uploaded successfully, All systems online - {count} rows imported."
                    
                    
                    if st.session_state["app_mode"] == "real":     # if real data exists after this import
                        from app.core.database import SessionLocal, SaleRecord
                        db = SessionLocal()
                        current_real_count = db.query(SaleRecord).filter(SaleRecord.is_synthetic == False).count()
                        db.close()
                        
                        if current_real_count > 0:
                            st.info("""
                        💡 **Recommendation:** For the most accurate forecasts, click **Clear Synthetic Data** 
                        in the Danger Zone below. This removes demo data so the model and dashboard reflect
                        only your real sales - giving you genuinely accurate predictions.
                            """)
                    
                    del st.session_state["upload_result"]
                    del st.session_state["upload_mapping"]
                    
                    st.rerun()
            
    
# ───── Footer ────────────────────

st.markdown(f"""
<div class="footer">
    © 1910 - 2026 Hari Chand Anand & Co. All Rights Reserved. <br>
    Forecasting & Inventory Management System - Built for internal use only.
</div>
""", unsafe_allow_html=True)