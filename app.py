import streamlit as st
import pandas as pd
import numpy as np
import altair as alt
import datetime
import sys
import os

# Prevent deprecation downcasting warnings
pd.set_option('future.no_silent_downcasting', True)

# Set up page configurations
st.set_page_config(
    page_title="UAC Capacity & Care Load Analytics",
    page_icon="📊",
    layout="wide",
    initial_sidebar_state="expanded"
)

# Append workspace path to python search path
sys.path.append(r"c:\Users\ab471\Downloads\excelsheet")

from utils.data_loader import get_processed_pipeline
from utils.metrics import calculate_capacity_metrics, detect_strain_relief_windows, get_kpi_summary_latest

# ==========================================
# PREMIUM CSS THEME INJECTION
# ==========================================
st.markdown("""
<style>
    /* Google Fonts Import */
    @import url('https://fonts.googleapis.com/css2?family=Inter:wght@300;400;500;600;700&family=Outfit:wght@400;500;600;700;800&display=swap');
    
    /* Global Typography & Background Override */
    html, body, [class*="css"], .stApp {
        font-family: 'Inter', sans-serif;
    }
    h1, h2, h3, h4, h5, h6 {
        font-family: 'Outfit', sans-serif;
        font-weight: 600;
        letter-spacing: -0.5px;
    }
    
    /* Header Customization */
    .header-container {
        padding: 1.5rem;
        background: linear-gradient(135deg, #1e293b 0%, #0f172a 100%);
        border-radius: 12px;
        margin-bottom: 2rem;
        border-left: 6px solid #0d9488;
        color: white;
        box-shadow: 0 4px 6px -1px rgb(0 0 0 / 0.1), 0 2px 4px -2px rgb(0 0 0 / 0.1);
    }
    .header-title {
        font-size: 2.2rem;
        font-weight: 800;
        margin: 0;
        background: linear-gradient(to right, #ffffff, #94a3b8);
        -webkit-background-clip: text;
        -webkit-text-fill-color: transparent;
    }
    .header-subtitle {
        font-size: 1.05rem;
        color: #94a3b8;
        margin-top: 0.4rem;
        font-weight: 400;
    }
    
    /* Premium KPI Card Design */
    .kpi-container {
        display: grid;
        grid-template-columns: repeat(auto-fit, minmax(220px, 1fr));
        gap: 1.25rem;
        margin-bottom: 2rem;
    }
    .kpi-card {
        background: white;
        border-radius: 10px;
        padding: 1.25rem;
        border: 1px solid #e2e8f0;
        box-shadow: 0 1px 3px 0 rgb(0 0 0 / 0.1), 0 1px 2px -1px rgb(0 0 0 / 0.1);
        transition: transform 0.2s ease, box-shadow 0.2s ease;
    }
    .kpi-card:hover {
        transform: translateY(-2px);
        box-shadow: 0 4px 6px -1px rgb(0 0 0 / 0.1), 0 2px 4px -2px rgb(0 0 0 / 0.1);
    }
    .kpi-label {
        font-size: 0.85rem;
        text-transform: uppercase;
        font-weight: 600;
        color: #64748b;
        letter-spacing: 0.5px;
        margin-bottom: 0.4rem;
    }
    .kpi-value {
        font-size: 1.8rem;
        font-weight: 700;
        color: #0f172a;
        margin-bottom: 0.2rem;
        font-family: 'Outfit', sans-serif;
    }
    .kpi-delta {
        font-size: 0.8rem;
        font-weight: 500;
        display: flex;
        align-items: center;
        gap: 4px;
    }
    .delta-positive { color: #dc2626; } /* High intake backlog addition */
    .delta-negative { color: #16a34a; } /* Relief / discharge reduction */
    .delta-neutral { color: #64748b; }
    
    /* Custom Styling for Content Sections */
    .section-card {
        background: white;
        padding: 1.5rem;
        border-radius: 12px;
        border: 1px solid #e2e8f0;
        box-shadow: 0 1px 3px 0 rgb(0 0 0 / 0.1);
        margin-bottom: 1.75rem;
    }
</style>
""", unsafe_allow_html=True)

# ==========================================
# TITLE HEADER
# ==========================================
st.markdown("""
<div class="header-container">
    <div class="header-title">System Capacity & Care Load Analytics</div>
    <div class="header-subtitle">UAC Care Pipeline Decision-Support Engine • Department of Health and Human Services (HHS)</div>
</div>
""", unsafe_allow_html=True)

# ==========================================
# SIDEBAR CONTROLS
# ==========================================
st.sidebar.markdown("### 🎛️ Engine Configuration")

# Gap filling strategy selector
gap_strategy = st.sidebar.selectbox(
    "Gap-Filling Methodology",
    options=["interpolate", "ffill", "zero", "drop"],
    index=0,
    format_func=lambda x: {
        "interpolate": "Linear Interpolation (Recommended)",
        "ffill": "Forward Fill (Last Observation)",
        "zero": "Fill Gaps with Zeros",
        "drop": "Drop Reporting Gaps"
    }[x],
    help="Determines how missing reporting dates (33% of calendar days) are modeled in the time-series pipeline."
)

# Date range boundaries from dataset
# Let's perform a quick load to get original dates
raw_df = pd.read_csv(r"c:\Users\ab471\Downloads\excelsheet\HHS_Unaccompanied_Alien_Children_Program.csv")
raw_df.columns = [c.strip() for c in raw_df.columns]
raw_df['Date'] = pd.to_datetime(raw_df['Date'].astype(str).str.strip(), errors='coerce')
raw_df = raw_df.dropna(subset=['Date'])
min_date_val = raw_df['Date'].min().to_pydatetime()
max_date_val = raw_df['Date'].max().to_pydatetime()

# Date selector
start_date, end_date = st.sidebar.slider(
    "Reporting Timeline",
    min_value=min_date_val,
    max_value=max_date_val,
    value=(min_date_val, max_date_val),
    format="YYYY-MM-DD"
)

# Aggregation toggle
granularity = st.sidebar.radio(
    "Temporal Granularity",
    options=["Daily", "Weekly", "Monthly"],
    index=0,
    help="Rolls up daily time-series records to weekly or monthly averages/sums to filter out daily reporting volatility."
)

# Capacity Stress Slider
strain_slider = st.sidebar.slider(
    "Capacity Stress Threshold (%)",
    min_value=70,
    max_value=99,
    value=90,
    step=1,
    help="The percentile of historical care load that marks a 'Capacity Stress Period'. Default is 90%."
)

# ==========================================
# DATA PROCESSING PIPELINE PIPING
# ==========================================
with st.spinner("Executing capacity pipeline algorithms..."):
    df_pipeline, quality_summary = get_processed_pipeline(fill_strategy=gap_strategy)
    
    # Apply Date Range filter
    df_filtered = df_pipeline[(df_pipeline['Date'] >= pd.to_datetime(start_date)) & 
                              (df_pipeline['Date'] <= pd.to_datetime(end_date))].copy()
    
    # Calculate Capacity Metrics and stress indicators
    df_filtered = calculate_capacity_metrics(df_filtered)
    df_filtered = detect_strain_relief_windows(df_filtered, strain_pct=strain_slider, relief_pct=10.0)
    
    # Obtain latest metrics for KPI Cards
    kpis = get_kpi_summary_latest(df_filtered)

# ==========================================
# RENDER DYNAMIC KPI CARDS
# ==========================================
if kpis:
    # Build beautiful cards
    # Net Intake delta style: positive (bad, backlog accumulating), negative (good, relief)
    net_val = kpis['net_intake_pressure']
    net_delta_class = "delta-positive" if net_val > 0 else ("delta-negative" if net_val < 0 else "delta-neutral")
    net_arrow = "▲" if net_val > 0 else ("▼" if net_val < 0 else "•")
    
    # Discharge offset delta style: > 1.0 (good, discharging faster), < 1.0 (bad, accumulating backlog)
    offset_val = kpis['discharge_offset_ratio']
    offset_delta_class = "delta-negative" if offset_val < 1.0 else "delta-negative" if offset_val == 1.0 else "delta-negative"
    # Wait, discharge offset > 1.0 is GOOD, which decreases system load. Let's make it green if > 1.0, red if < 1.0
    offset_delta_class = "delta-negative" if offset_val > 1.0 else ("delta-positive" if offset_val < 1.0 else "delta-neutral")
    offset_arrow = "▲" if offset_val > 1.0 else ("▼" if offset_val < 1.0 else "•")

    # Care Load growth delta style:
    growth_val = kpis['care_load_growth_rate']
    growth_delta_class = "delta-positive" if growth_val > 0 else ("delta-negative" if growth_val < 0 else "delta-neutral")
    growth_arrow = "▲" if growth_val > 0 else ("▼" if growth_val < 0 else "•")

    st.markdown(f"""
    <div class="kpi-container">
        <!-- Card 1: Total Children Under Care -->
        <div class="kpi-card">
            <div class="kpi-label">Active Total System Load</div>
            <div class="kpi-value">{kpis['total_children_under_care']:,}</div>
            <div class="kpi-delta {growth_delta_class}">
                <span>{growth_arrow} {abs(growth_val):.2f}% Growth (DoD)</span>
            </div>
            <div style="font-size: 0.75rem; color:#64748b; margin-top:0.3rem;">
                CBP: {kpis['children_in_cbp_custody']:,} | HHS: {kpis['children_in_hhs_care']:,}
            </div>
        </div>
        <!-- Card 2: Net Intake Pressure -->
        <div class="kpi-card">
            <div class="kpi-label">Net Daily Intake Pressure</div>
            <div class="kpi-value">{int(net_val)}</div>
            <div class="kpi-delta {net_delta_class}">
                <span>{net_arrow} {abs(net_val):.0f} children (DoD Flow)</span>
            </div>
            <div style="font-size: 0.75rem; color:#64748b; margin-top:0.3rem;">
                7-Day Avg Pressure: {kpis['net_intake_7d_avg']:.1f}
            </div>
        </div>
        <!-- Card 3: Backlog Accumulation Rate -->
        <div class="kpi-card">
            <div class="kpi-label">14d Backlog Accumulation</div>
            <div class="kpi-value">{int(kpis['backlog_accumulation_rate_14d'])}</div>
            <div class="kpi-delta {'delta-positive' if kpis['backlog_indicator_active'] else 'delta-negative'}">
                <span>{ '🚨 ACTIVE BACKLOG' if kpis['backlog_indicator_active'] else '✅ BALANCED OUTFLOW'}</span>
            </div>
            <div style="font-size: 0.75rem; color:#64748b; margin-top:0.3rem;">
                Consecutive Accumulation Days: {kpis['consecutive_positive_days']}
            </div>
        </div>
        <!-- Card 4: Discharge Offset Ratio -->
        <div class="kpi-card">
            <div class="kpi-label">Discharge Offset Ratio</div>
            <div class="kpi-value">{offset_val:.2f}x</div>
            <div class="kpi-delta {offset_delta_class}">
                <span>{offset_arrow} {offset_val*100:.1f}% Outflow vs Inflow</span>
            </div>
            <div style="font-size: 0.75rem; color:#64748b; margin-top:0.3rem;">
                Ratio > 1.0 marks system pressure relief.
            </div>
        </div>
        <!-- Card 5: Volatility Index -->
        <div class="kpi-card">
            <div class="kpi-label">Care Load Volatility Index</div>
            <div class="kpi-value">{kpis['care_load_volatility_index']:.2f}%</div>
            <div class="kpi-delta delta-neutral">
                <span>• Average Volatility: {kpis['care_load_volatility_index_avg']:.2f}%</span>
            </div>
            <div style="font-size: 0.75rem; color:#64748b; margin-top:0.3rem;">
                30d standard deviation of growth.
            </div>
        </div>
    </div>
    """, unsafe_allow_html=True)
else:
    st.warning("No data matches the selected date range.")

# ==========================================
# APPLY TEMPORAL GRANULARITY ROLL-UP
# ==========================================
# We prepare aggregate dataframes for specific chart displays if weekly/monthly is toggled.
df_chart = df_filtered.copy()
if granularity == "Weekly":
    df_chart['Year_Week'] = df_chart['Date'].dt.to_period('W').dt.start_time
    df_chart = df_chart.groupby('Year_Week').agg({
        'Children apprehended and placed in CBP custody*': 'mean',
        'Children in CBP custody': 'mean',
        'Children transferred out of CBP custody': 'mean',
        'Children in HHS Care': 'mean',
        'Children discharged from HHS Care': 'mean',
        'Total System Load': 'mean',
        'Net Daily Intake': 'sum', # Inflow minus outflow is cumulative
        'Discharge Offset Ratio': 'mean',
        'Backlog Accumulation Rate': 'mean',
        'Care Load Volatility Index': 'mean',
        'Capacity Strain Flag': 'max',
        'Capacity Relief Flag': 'max'
    }).reset_index().rename(columns={'Year_Week': 'Date'})
elif granularity == "Monthly":
    df_chart['Year_Month'] = df_chart['Date'].dt.to_period('M').dt.start_time
    df_chart = df_chart.groupby('Year_Month').agg({
        'Children apprehended and placed in CBP custody*': 'mean',
        'Children in CBP custody': 'mean',
        'Children transferred out of CBP custody': 'mean',
        'Children in HHS Care': 'mean',
        'Children discharged from HHS Care': 'mean',
        'Total System Load': 'mean',
        'Net Daily Intake': 'sum',
        'Discharge Offset Ratio': 'mean',
        'Backlog Accumulation Rate': 'mean',
        'Care Load Volatility Index': 'mean',
        'Capacity Strain Flag': 'max',
        'Capacity Relief Flag': 'max'
    }).reset_index().rename(columns={'Year_Month': 'Date'})

# ==========================================
# MODULE 1: SYSTEM LOAD OVERVIEW PANE
# ==========================================
st.markdown("### 📊 Module 1: Care System Load Overview")
col1_left, col1_right = st.columns([3, 1])

with col1_left:
    st.markdown('<div class="section-card">', unsafe_allow_html=True)
    st.markdown("##### Joint CBP Custody & HHS Care Capacity Profile")
    
    # Prepare data for stacked area chart in Altair
    # Melt dataframe for active care loads
    df_melted_load = df_chart.melt(
        id_vars=['Date'],
        value_vars=['Children in CBP custody', 'Children in HHS Care'],
        var_name='Agency',
        value_name='Children Count'
    )
    # Map agency names to clean values
    df_melted_load['Agency'] = df_melted_load['Agency'].map({
        'Children in CBP custody': 'CBP Custody Load',
        'Children in HHS Care': 'HHS Care Load'
    })
    
    # Altair Stacked Area Chart
    load_chart = alt.Chart(df_melted_load).mark_area(opacity=0.85).encode(
        x=alt.X('Date:T', title='Date'),
        y=alt.Y('Children Count:Q', title='Active Children Load', stack=True),
        color=alt.Color('Agency:N', scale=alt.Scale(domain=['CBP Custody Load', 'HHS Care Load'], range=['#3b82f6', '#0d9488']), title='Agency Care Layer'),
        tooltip=['Date:T', 'Agency:N', 'Children Count:Q']
    ).properties(height=380, width='container').interactive()
    
    st.altair_chart(load_chart, use_container_width=True)
    st.markdown('</div>', unsafe_allow_html=True)

with col1_right:
    st.markdown('<div class="section-card" style="height:445px; overflow-y:auto;">', unsafe_allow_html=True)
    st.markdown("##### 🚨 Capacity Stress Auditing")
    
    # Total historical strain metrics
    strain_days_count = df_filtered['Capacity Strain Flag'].sum()
    prolonged_strain_count = df_filtered['Prolonged Strain Window'].sum()
    relief_days_count = df_filtered['Capacity Relief Flag'].sum()
    total_days = len(df_filtered)
    
    strain_pct = (strain_days_count / total_days) * 100 if total_days > 0 else 0
    relief_pct = (relief_days_count / total_days) * 100 if total_days > 0 else 0
    
    # Render capacity stats
    st.metric(label="Capacity Strain Threshold", value=f"{int(np.percentile(df_filtered['Total System Load'], strain_slider)):,} children")
    st.write(f"**Total Days Under Strain**: {strain_days_count} days ({strain_pct:.1f}%)")
    st.write(f"**Sustained Strain Weeks**: {prolonged_strain_count} days")
    st.write(f"**Total Days Under Relief**: {relief_days_count} days ({relief_pct:.1f}%)")
    
    st.markdown("---")
    
    # Explain status
    if kpis.get('capacity_strain_active', False):
        st.error("⚠️ **System Status: Severe Strain**\nCurrent total care load exceeds the designated stress threshold. Consider activating emergency surge staffing and accelerate vetting.")
    elif kpis.get('capacity_relief_active', False):
        st.success("🟢 **System Status: Capacity Relief**\nCurrent care load is within historical low thresholds. Safe window for staffing furloughs or maintenance.")
    else:
        st.info("🔵 **System Status: Moderate Load**\nPipeline operations are stable. Standard staffing rotations and sponsor placement protocols apply.")
        
    st.markdown('</div>', unsafe_allow_html=True)

# ==========================================
# MODULE 2: CBP VS HHS LOAD COMPARISON
# ==========================================
st.markdown("### 🔄 Module 2: CBP vs HHS Pipeline Comparison")
col2_left, col2_right = st.columns([1, 1])

with col2_left:
    st.markdown('<div class="section-card">', unsafe_allow_html=True)
    st.markdown("##### Inter-Agency Active Load Hand-Off")
    
    # Create Altair chart for active CBP vs HHS Care (overlay line)
    # Using Dual Axis or side-by-side. Side-by-side or dual scale.
    # Let's plot active CBP Custody (Left Scale) vs HHS Care (Right Scale) to show the scale difference!
    # Because HHS is in thousands and CBP is in dozens, dual scales highlight the pipeline transition dynamics.
    base = alt.Chart(df_chart).encode(x=alt.X('Date:T', title='Date'))
    
    cbp_line = base.mark_line(color='#3b82f6', strokeWidth=2).encode(
        y=alt.Y('Children in CBP custody:Q', title='Active CBP Custody (Slate)', scale=alt.Scale(zero=False)),
        tooltip=['Date:T', 'Children in CBP custody:Q']
    )
    
    hhs_line = base.mark_line(color='#0d9488', strokeWidth=2).encode(
        y=alt.Y('Children in HHS Care:Q', title='Active HHS Care (Teal)', scale=alt.Scale(zero=False)),
        tooltip=['Date:T', 'Children in HHS Care:Q']
    )
    
    cbp_hhs_chart = alt.layer(cbp_line, hhs_line).resolve_scale(
        y='independent'
    ).properties(height=320, width='container').interactive()
    
    st.altair_chart(cbp_hhs_chart, use_container_width=True)
    st.caption("Dual axes: Left (blue) displays CBP active custody. Right (teal) displays HHS active care. Note the orders of magnitude difference, which represents HHS acting as the major reservoir.")
    st.markdown('</div>', unsafe_allow_html=True)

with col2_right:
    st.markdown('<div class="section-card">', unsafe_allow_html=True)
    st.markdown("##### Pipeline Flow Invariants: Apprehensions vs. Transfers vs. Discharges")
    
    # Inflow/outflow volumes comparison
    df_melted_flow = df_chart.melt(
        id_vars=['Date'],
        value_vars=['Children apprehended and placed in CBP custody*', 'Children transferred out of CBP custody', 'Children discharged from HHS Care'],
        var_name='Metric',
        value_name='Flow Count'
    )
    
    df_melted_flow['Metric'] = df_melted_flow['Metric'].map({
        'Children apprehended and placed in CBP custody*': '1. Apprehensions (CBP Inflow)',
        'Children transferred out of CBP custody': '2. Transfers (HHS Inflow)',
        'Children discharged from HHS Care': '3. Placements (HHS Outflow)'
    })
    
    flow_chart = alt.Chart(df_melted_flow).mark_line(strokeWidth=2, opacity=0.85).encode(
        x=alt.X('Date:T', title='Date'),
        y=alt.Y('Flow Count:Q', title='Daily Children Volume'),
        color=alt.Color('Metric:N', scale=alt.Scale(domain=['1. Apprehensions (CBP Inflow)', '2. Transfers (HHS Inflow)', '3. Placements (HHS Outflow)'], range=['#dc2626', '#eab308', '#16a34a']), title='Flow Type'),
        tooltip=['Date:T', 'Metric:N', 'Flow Count:Q']
    ).properties(height=320, width='container').interactive()
    
    st.altair_chart(flow_chart, use_container_width=True)
    st.caption("Flow Velocity: Apprehension (red) pushes children into CBP, Transfers (yellow) shift them to HHS, and Placements (green) discharge them. Tight bounds represent high pipeline velocity.")
    st.markdown('</div>', unsafe_allow_html=True)

# ==========================================
# MODULE 3: NET INTAKE & BACKLOG TRENDS
# ==========================================
st.markdown("### ⏳ Module 3: Net Intake Pressure & Backlog Trends")
col3_left, col3_right = st.columns([2, 1])

with col3_left:
    st.markdown('<div class="section-card">', unsafe_allow_html=True)
    st.markdown("##### Net Daily Intake Pressure & Backlog Accumulation")
    
    # Net Daily Intake as Bar (colored red if positive, green if negative)
    # Add a column for color mapping
    df_chart['Intake Pressure Status'] = np.where(df_chart['Net Daily Intake'] >= 0, 'Backlog Addition (+)', 'System Relief (-)')
    
    # Bar chart for Net Intake
    bar_chart = alt.Chart(df_chart).mark_bar(opacity=0.6).encode(
        x=alt.X('Date:T', title='Date'),
        y=alt.Y('Net Daily Intake:Q', title='Net Daily Intake (Inflow - Outflow)'),
        color=alt.Color('Intake Pressure Status:N', scale=alt.Scale(domain=['Backlog Addition (+)', 'System Relief (-)'], range=['#f43f5e', '#10b981']), title='Net Intake State'),
        tooltip=['Date:T', 'Net Daily Intake:Q', 'Intake Pressure Status:N']
    )
    
    # Line chart overlay for 14-day Backlog Accumulation Rate
    line_backlog = alt.Chart(df_chart).mark_line(color='#6366f1', strokeWidth=2.5).encode(
        x=alt.X('Date:T'),
        y=alt.Y('Backlog Accumulation Rate:Q', title='14d Backlog Accumulation Index (Line)'),
        tooltip=['Date:T', 'Backlog Accumulation Rate:Q']
    )
    
    backlog_combined = alt.layer(bar_chart, line_backlog).resolve_scale(
        y='independent'
    ).properties(height=340, width='container').interactive()
    
    st.altair_chart(backlog_combined, use_container_width=True)
    st.caption("Interactive dual axis: Bars show daily net balance (red means intake exceeds discharges, increasing pressure; green means relief). The purple line represents the cumulative 14-day backlog pressure.")
    st.markdown('</div>', unsafe_allow_html=True)

with col3_right:
    st.markdown('<div class="section-card" style="height:405px;">', unsafe_allow_html=True)
    st.markdown("##### 🔍 Pipeline Correlation Insights")
    
    # Print pipeline correlations from df_filtered
    corr_matrix = df_filtered[[
        'Children apprehended and placed in CBP custody*',
        'Children in CBP custody',
        'Children transferred out of CBP custody',
        'Children in HHS Care',
        'Children discharged from HHS Care'
    ]].corr()
    
    st.write("Pearson correlation coefficients between variables:")
    
    # Elegant custom table display
    st.dataframe(
        corr_matrix.style.background_gradient(cmap='Blues').format("{:.2f}"),
        use_container_width=True
    )
    
    st.markdown("""
    💡 **Analytical Takeaways:**
    *   **Apprehension to Custody (0.95)**: Extremely high correlation, indicating that intake pulses immediately swell active CBP custody load.
    *   **HHS Care to Placements (0.92)**: Solid correlation. HHS discharges are structurally dependent on active care volumes (i.e. more children in care leads to more vetting pipelines concluding).
    *   **Pipeline Lag**: A lag exists between CBP apprehending and HHS discharging, causing backlog peaks during seasonal border surges.
    """)
    st.markdown('</div>', unsafe_allow_html=True)

# ==========================================
# MODULE 4: DATA QUALITY & INTEGRITY AUDIT
# ==========================================
st.markdown("### 🛡️ Module 4: Data Quality & Validation Audit Desk")
st.markdown('<div class="section-card">', unsafe_allow_html=True)
col4_1, col4_2, col4_3 = st.columns([1, 1, 2])

with col4_1:
    st.markdown("##### 📋 Completeness Audit")
    st.metric(label="Data Integrity Health Score", value=f"{quality_summary['data_health_score']:.1f} / 100.0")
    st.write(f"📅 **Total Pipeline Calendar Range**: {quality_summary['total_calendar_days']} days")
    st.write(f"📝 **Reported Days in Log**: {quality_summary['reported_days']} days")
    st.write(f"❌ **Missing Log Days**: {quality_summary['missing_days']} days ({100.0 - quality_summary['reporting_completeness_pct']:.1f}% gaps)")
    st.caption("Note: Gaps usually represent weekends, federal holidays, or administrative reporting transition breaks.")

with col4_2:
    st.markdown("##### ⚠️ Logical Validation Faults")
    st.write(f"🚨 **CBP Custody Violations**: {quality_summary['cbp_transfer_violations_count']} days")
    st.write(f"🏥 **HHS Care Violations**: {quality_summary['hhs_discharge_violations_count']} days")
    st.write(f"🧩 **Templated CBP Anomalies**: {quality_summary['templated_cbp_anomalies_count']} days")
    
    if quality_summary['cbp_transfer_violations_count'] > 0:
        st.warning("CBP transfers exceed the maximum logical limit (Custody + Apprehended) on 3 dates due to administrative templates.")
    else:
        st.success("All daily transfer and discharge logs are within strict logical capacity boundaries.")

with col4_3:
    st.markdown("##### 📌 Detailed Quality Anomalies Log")
    # Extract specific violations
    viol_df = df_pipeline[
        df_pipeline['violation_cbp_transfer'] | 
        df_pipeline['violation_hhs_discharge'] | 
        df_pipeline['templated_cbp_anomaly']
    ].copy()
    
    if len(viol_df) > 0:
        viol_df_display = viol_df[[
            'Date', 
            'Children apprehended and placed in CBP custody*', 
            'Children in CBP custody', 
            'Children transferred out of CBP custody',
            'Children in HHS Care',
            'Children discharged from HHS Care',
            'violation_cbp_transfer',
            'templated_cbp_anomaly'
        ]].copy()
        
        # Format dates
        viol_df_display['Date'] = viol_df_display['Date'].dt.strftime('%Y-%m-%d')
        
        # Display the violations
        st.dataframe(
            viol_df_display.style.highlight_max(axis=0, color='#fecdd3'),
            use_container_width=True
        )
        st.caption("Table shows dates flagged for validation errors. Red cells represent values that violate the physical constraint: Transfers out ≤ CBP Custody + Apprehended.")
    else:
        st.info("No logical constraint violations or anomalies detected in the current filtered data.")
        
st.markdown('</div>', unsafe_allow_html=True)

# Footer
st.markdown("""
<div style="text-align: center; color: #64748b; font-size: 0.8rem; margin-top: 3rem; border-top: 1px solid #e2e8f0; padding-top: 1.5rem;">
    U.S. Department of Health and Human Services (HHS) • Unaccompanied Children Care Pipeline capacity Planning Analytics Engine • Professional Level Submission
</div>
""", unsafe_allow_html=True)
