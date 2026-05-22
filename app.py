import streamlit as st
import pandas as pd
import numpy as np
import plotly.express as px
import plotly.graph_objects as go
from datetime import datetime

# ==========================================
# 1. PAGE CONFIG & STYLING
# ==========================================
st.set_page_config(page_title="Smart Factory | PdM Dashboard", layout="wide")

st.markdown("""
    <style>
    /* Metric Card Background and Borders */
    [data-testid="stMetric"] { 
        background-color: #1a1c24; 
        padding: 20px; 
        border-radius: 15px; 
        border-left: 5px solid #deff9a; 
        box-shadow: 0 4px 6px rgba(0,0,0,0.3);
    }
    
    /* Brighten Metric Labels */
    [data-testid="stMetricLabel"] > div {
        color: #a0aab5 !important;
        font-size: 16px !important;
        font-weight: 600 !important;
    }
    
    /* Emphasize Metric Values */
    [data-testid="stMetricValue"] > div {
        color: #ffffff !important;
        font-size: 38px !important;
        font-weight: 800 !important;
    }
    
    /* Alert Box Styling */
    .alert-box {
        background-color: #3b1c1c;
        border-left: 5px solid #ff4b4b;
        padding: 15px;
        border-radius: 5px;
        margin-bottom: 10px;
    }
    </style>
    """, unsafe_allow_html=True)

# ==========================================
# 2. DATA LOADING
# ==========================================
@st.cache_data
def load_data():
    df = pd.read_csv('FD002_CW2_engineered.csv')
    return df

try:
    df = load_data()
except:
    st.error("Engineered data file not found. Please ensure 'FD002_CW2_engineered.csv' exists.")
    st.stop()

# ==========================================
# 3. SIDEBAR / FILTERS (MOVED UP FOR LOGIC SYNC)
# ==========================================
st.sidebar.title("Deep Dive Diagnostics")
st.sidebar.markdown("Select an engine below for root-cause analysis.")

engine_ids = sorted(df['unit_id'].unique())
selected_engine = st.sidebar.selectbox("Select Engine ID to Inspect", engine_ids)
user_role = st.sidebar.radio("User Perspective", ["Maintenance Engineer", "CFO (Finance)", "Supply Chain Manager"])

# Filter data for selected engine to determine max slider length
engine_data = df[df['unit_id'] == selected_engine].sort_values('time_cycle')
max_cycle = int(engine_data['time_cycle'].max())

# Timeline Slider defines the "Global Time Step"
default_cycle = max(1, max_cycle - 50)
selected_cycle = st.sidebar.slider("Time Machine (Flight Cycle)", 1, max_cycle, default_cycle)
current_row = engine_data[engine_data['time_cycle'] == selected_cycle].iloc[0]

# ==========================================
# 4. FLEET-WIDE ALERTS (DYNAMICALLY UPDATED)
# ==========================================
st.title("Predictive Maintenance Suite")
st.markdown(f"**System Status:** ONLINE | **Global Time Step:** Cycle {selected_cycle} | **Total Fleet:** {df['unit_id'].nunique()} Units")

# LOGIC FIX: Filter the ENTIRE fleet data up to the currently selected cycle
# This synchronizes the top alerts with the user's slider input.
current_fleet_data = df[df['time_cycle'] <= selected_cycle]
latest_fleet_status = current_fleet_data.groupby('unit_id').last().reset_index()

# Find the top 5 critical engines at this exact cycle in time
critical_engines = latest_fleet_status[latest_fleet_status['RUL'] <= 50].nsmallest(5, 'RUL')

st.markdown("### Fleet-Wide Active Alerts (Top 5 Critical Units)")

if not critical_engines.empty:
    alert_cols = st.columns(len(critical_engines))
    for i, (_, row) in enumerate(critical_engines.iterrows()):
        unit_id = int(row['unit_id'])
        rul = int(row['RUL'])
        with alert_cols[i]:
            st.markdown(f"""
                <div class="alert-box">
                    <h4 style="color:#ff4b4b; margin:0;">Engine #{unit_id}</h4>
                    <p style="margin:0; font-size:14px; color:#f5f5f5;">RUL: <b>{rul} Cycles</b></p>
                    <p style="margin:0; font-size:12px; color:#ffb4b4;">Immediate Action Required</p>
                </div>
            """, unsafe_allow_html=True)
else:
    st.info("All fleet engines are currently operating within safe margins at this cycle.")

st.markdown("---")

# ==========================================
# 5. KPI ROW (Engine Specific)
# ==========================================
st.subheader(f"Unit #{selected_engine} Telemetry ({user_role} View)")

col1, col2, col3, col4 = st.columns(4)

with col1:
    st.metric("Current Age", f"{selected_cycle} Cycles", delta="Flight Hours")

with col2:
    predicted_rul = int(current_row['RUL'])
    color = "normal" if predicted_rul > 100 else "off"
    st.metric("Predicted RUL", f"{predicted_rul} Cycles", delta_color=color)

with col3:
    health_score = max(0, min(100, int((predicted_rul / 200) * 100)))
    st.metric("Health Score", f"{health_score}%")

with col4:
    if user_role == "Maintenance Engineer":
        st.metric("Regime Index", int(current_row['Regime_Cluster']))
    elif user_role == "CFO (Finance)":
        penalty_risk = "LOW" if predicted_rul > 50 else "CRITICAL"
        st.metric("Penalty Risk", penalty_risk)
    else:
        st.metric("Spare Part Status", "Available" if predicted_rul > 40 else "Ordered")

st.markdown("<br>", unsafe_allow_html=True)

# ==========================================
# 6. MAIN VISUALIZATIONS
# ==========================================
left_col, right_col = st.columns([1, 2])

with left_col:
    st.markdown("**Regime Distribution**")
    regime_counts = engine_data[engine_data['time_cycle'] <= selected_cycle]['Regime_Cluster'].value_counts()
    fig_pie = px.pie(values=regime_counts.values, names=regime_counts.index, 
                     hole=0.4, color_discrete_sequence=px.colors.sequential.Greens_r)
    fig_pie.update_layout(paper_bgcolor='rgba(0,0,0,0)', plot_bgcolor='rgba(0,0,0,0)', margin=dict(t=0, b=0, l=0, r=0))
    st.plotly_chart(fig_pie, use_container_width=True)

with right_col:
    st.markdown("**Sensor Telemetry: Degradation Drift**")
    fig_trend = go.Figure()
    fig_trend.add_trace(go.Scatter(x=engine_data['time_cycle'], y=engine_data['s_11_smooth'],
                                   mode='lines', name='Sensor 11 (Smooth)',
                                   line=dict(color='#deff9a', width=4)))
    fig_trend.add_vline(x=selected_cycle, line_width=2, line_dash="dash", line_color="red")
    fig_trend.update_layout(xaxis_title="Cycles", yaxis_title="Normalized Value",
                            paper_bgcolor='rgba(0,0,0,0)', plot_bgcolor='rgba(0,0,0,0)', margin=dict(t=0, b=0, l=0, r=0))
    st.plotly_chart(fig_trend, use_container_width=True)

# ==========================================
# 7. MODEL PREDICTIONS
# ==========================================
st.markdown("**RUL Prediction Trajectory**")
fig_rul = px.line(engine_data, x='time_cycle', y='RUL')
fig_rul.add_hline(y=50, line_dash="dot", line_color="red", annotation_text="Maintenance Threshold")
fig_rul.update_traces(line_color='#a8e063')
fig_rul.update_layout(paper_bgcolor='rgba(0,0,0,0)', plot_bgcolor='rgba(0,0,0,0)', margin=dict(t=0, b=0, l=0, r=0))
st.plotly_chart(fig_rul, use_container_width=True)

# ==========================================
# 8. RECOMMENDATIONS (Footer)
# ==========================================
st.markdown("### Process Recommendations")
rec_col1, rec_col2 = st.columns(2)

if predicted_rul <= 50:
    rec_col1.error(f"**URGENT:** Engine #{selected_engine} has entered the 'Red Zone'. Schedule immediate maintenance.")
    rec_col2.warning("**COST ALERT:** Proactive maintenance now saves approx. \$25k in a2 penalties.")
else:
    rec_col1.success(f"**STATUS:** Engine #{selected_engine} is operating within normal parameters.")
    rec_col2.info("**LOGISTICS:** No immediate spare parts required for this unit ID.")

st.sidebar.markdown("---")
st.sidebar.info("Model Accuracy (R²): 0.557 | MAE: 34.24")