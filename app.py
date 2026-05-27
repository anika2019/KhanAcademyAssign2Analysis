import streamlit as st
import pandas as pd
import numpy as np
import matplotlib.pyplot as plt
import matplotlib.patches as mpatches
import os

st.set_page_config(
    page_title="Khan Academy - Monthly Review Dashboard",
    page_icon="🎓",
    layout="wide",
    initial_sidebar_state="expanded"
)

# Premium UI styling
st.markdown("""
<style>
    .reportview-container {
        background: #f7f6f2
    }
    .metric-card {
        background-color: white;
        padding: 20px;
        border-radius: 10px;
        box-shadow: 0 4px 6px rgba(0, 0, 0, 0.05);
        border-left: 5px solid #01696f;
        margin-bottom: 20px;
    }
    .metric-title {
        font-size: 14px;
        color: #7a7974;
        font-weight: bold;
        text-transform: uppercase;
        margin-bottom: 5px;
    }
    .metric-value {
        font-size: 28px;
        color: #01696f;
        font-weight: bold;
    }
</style>
""", unsafe_allow_html=True)

# Colors
C_TEAL='#01696f'
C_ORANGE='#da7101'
C_BG='#f7f6f2'
C_RED='#a12c7b'
C_GREEN='#437a22'
C_MUTED='#7a7974'

st.title("🎓 Khan Academy — Monthly Review Meeting Analysis")
st.markdown("Interactive insights & actions dashboard for Program Leads and Nodal Officers.")

# Sidebar Filtering
default_file = "Program Lead  Assignment.xlsx"

if not os.path.exists(default_file):
    st.error(f"⚠️ Dataset file `{default_file}` not found. Please make sure it is in the same folder as `app.py`.")
    st.stop()

try:
    df_raw = pd.read_excel(default_file, sheet_name='Data Set')
    data_loaded = True
except Exception as e:
    st.error(f"Error loading Excel file: {e}")
    st.stop()

if data_loaded:
    # Preprocessing
    df_raw.columns = ['sno','district','blocks','schools','registered','al_w1','al_w2','al_w3','al_w4','val_w1','val_w2','val_w3','val_w4']
    for col in ['al_w1','al_w2','al_w3','al_w4','val_w1','val_w2','val_w3','val_w4']:
        df_raw[col] = df_raw[col].round().fillna(0).astype(int)

    # Feature Engineering
    df = df_raw.copy()
    df['avg_al'] = df[['al_w1','al_w2','al_w3','al_w4']].mean(axis=1).round(1)
    df['avg_val'] = df[['val_w1','val_w2','val_w3','val_w4']].mean(axis=1).round(1)
    df['activation_rate'] = (df['avg_al'] / df['registered'] * 100).round(1)
    df['engagement_depth'] = (df['avg_val'] / df['avg_al'].replace(0, np.nan) * 100).round(1)
    df['al_trend'] = df['al_w4'] - df['al_w1']
    
    def assign_tier(r):
        if r >= 60: return 'High (>=60%)'
        elif r >= 40: return 'Medium (40-60%)'
        else: return 'Low (<40%)'
    df['tier'] = df['activation_rate'].apply(assign_tier)

    # Sidebar filters
    st.sidebar.header("🔍 Filters")
    selected_tier = st.sidebar.multiselect("Filter by Tier", options=df['tier'].unique(), default=df['tier'].unique())
    
    # Filter dataset
    df_filtered = df[df['tier'].isin(selected_tier)]

    # Compute KPIs
    weekly_al = df_filtered[['al_w1','al_w2','al_w3','al_w4']].sum()
    weekly_val = df_filtered[['val_w1','val_w2','val_w3','val_w4']].sum()
    total_registered = df_filtered['registered'].sum()
    avg_al = weekly_al.mean()
    avg_val = weekly_val.mean()
    growing_districts = (df_filtered['al_trend'] > 0).sum()
    declining_districts = (df_filtered['al_trend'] < 0).sum()

    # Tabs
    tab1, tab2, tab3 = st.tabs(["📊 State Overview", "🔍 District Drill-down", "🚨 Action Items & Alerts"])

    with tab1:
        st.subheader("Key Performance Indicators (KPIs)")
        
        # Metric Cards Layout
        kpi1, kpi2, kpi3, kpi4 = st.columns(4)
        with kpi1:
            st.markdown(f"""<div class="metric-card">
                <div class="metric-title">Registered Students</div>
                <div class="metric-value">{total_registered:,}</div>
            </div>""", unsafe_allow_html=True)
        with kpi2:
            activation_pct = (avg_al / total_registered * 100) if total_registered > 0 else 0
            st.markdown(f"""<div class="metric-card">
                <div class="metric-title">State Activation Rate</div>
                <div class="metric-value">{activation_pct:.1f}%</div>
            </div>""", unsafe_allow_html=True)
        with kpi3:
            engagement_pct = (avg_val / avg_al * 100) if avg_al > 0 else 0
            st.markdown(f"""<div class="metric-card" style="border-left-color: {C_ORANGE};">
                <div class="metric-title">Engagement Depth</div>
                <div class="metric-value" style="color: {C_ORANGE};">{engagement_pct:.1f}%</div>
            </div>""", unsafe_allow_html=True)
        with kpi4:
            st.markdown(f"""<div class="metric-card" style="border-left-color: {C_GREEN if growing_districts >= declining_districts else C_RED};">
                <div class="metric-title">Growing vs Declining</div>
                <div class="metric-value" style="color: {C_GREEN if growing_districts >= declining_districts else C_RED};">🚀 {growing_districts} | 📉 {declining_districts}</div>
            </div>""", unsafe_allow_html=True)

        st.markdown("---")
        
        # Weekly trends & charts
        col1, col2 = st.columns(2)
        with col1:
            st.markdown("### Weekly Trends (Active vs Very Active Learners)")
            trend_chart_data = pd.DataFrame({
                'Active Learners': weekly_al.values,
                'Very Active Learners': weekly_val.values
            }, index=['W1', 'W2', 'W3', 'W4'])
            st.line_chart(trend_chart_data, color=[C_TEAL, C_ORANGE])

        with col2:
            st.markdown("### Activation Tier Distribution")
            tier_order = ['High (>=60%)', 'Medium (40-60%)', 'Low (<40%)']
            tier_counts = df_filtered['tier'].value_counts().reindex(tier_order).fillna(0)
            
            fig, ax = plt.subplots(figsize=(6, 4.2))
            fig.patch.set_facecolor(C_BG)
            ax.set_facecolor(C_BG)
            
            bars = ax.bar(tier_counts.index, tier_counts.values, color=[C_GREEN, C_TEAL, C_RED], edgecolor='white', width=0.5)
            for b in bars:
                ax.text(b.get_x() + b.get_width()/2, b.get_height() + 0.3, str(int(b.get_height())), ha='center', fontweight='bold')
            ax.spines['top'].set_visible(False)
            ax.spines['right'].set_visible(False)
            plt.tight_layout()
            st.pyplot(fig)

    with tab2:
        st.subheader("District-Level Deep Dive")
        
        col1, col2 = st.columns([2, 1])
        with col1:
            st.markdown("### Reach vs Engagement Depth Matrix")
            # Scatter Plot
            fig, ax = plt.subplots(figsize=(8, 5))
            fig.patch.set_facecolor(C_BG)
            ax.set_facecolor(C_BG)
            tier_colors = {'High (>=60%)': C_GREEN, 'Medium (40-60%)': C_TEAL, 'Low (<40%)': C_RED}
            
            for t, grp in df_filtered.groupby('tier'):
                ax.scatter(grp['activation_rate'], grp['engagement_depth'], c=tier_colors[t], label=t, s=grp['registered']/20+20, alpha=0.75, edgecolors='white', linewidths=0.6)
            
            ax.axvline(df['activation_rate'].mean(), color=C_MUTED, linestyle='--', alpha=0.5)
            ax.axhline(df['engagement_depth'].mean(), color=C_MUTED, linestyle='--', alpha=0.5)
            ax.set_xlabel('Activation Rate (%)')
            ax.set_ylabel('Engagement Depth (%)')
            ax.legend(title='Tier')
            ax.spines['top'].set_visible(False)
            ax.spines['right'].set_visible(False)
            plt.tight_layout()
            st.pyplot(fig)
            st.caption("Bubble size corresponds to the number of registered students in each district.")

        with col2:
            st.markdown("### Quick Statistics")
            st.write(df_filtered[['district','registered','activation_rate','engagement_depth','al_trend']].describe())

        st.markdown("---")
        
        # Top 15 and Bottom 15
        st.subheader("Performance Standouts")
        col_top, col_bot = st.columns(2)
        
        with col_top:
            st.markdown("#### Top 10 Districts (by Activation Rate)")
            top_10 = df_filtered.nlargest(10, 'activation_rate')[['district', 'activation_rate', 'engagement_depth', 'al_trend']]
            st.dataframe(top_10.style.format({'activation_rate': '{:.1f}%', 'engagement_depth': '{:.1f}%'}))

        with col_bot:
            st.markdown("#### Bottom 10 Districts (by Activation Rate)")
            bot_10 = df_filtered.nsmallest(10, 'activation_rate')[['district', 'activation_rate', 'engagement_depth', 'al_trend']]
            st.dataframe(bot_10.style.format({'activation_rate': '{:.1f}%', 'engagement_depth': '{:.1f}%'}))

        st.markdown("---")
        st.markdown("### Raw District Dataset")
        st.dataframe(df_filtered)

    with tab3:
        st.subheader("Critical Alerts & Strategic Action Items")
        
        # Identify Critical Districts
        critical_df = df[(df['tier'] == 'Low (<40%)') & (df['al_trend'] < 0)]
        
        st.error(f"🚨 **CRITICAL DISTRICT ALERT**: There are **{len(critical_df)}** districts categorized under the 'Low' activation tier (<40%) that are experiencing declining weekly active learner trends.")
        
        st.dataframe(critical_df[['district', 'registered', 'activation_rate', 'al_trend']].sort_values('al_trend').rename(columns={
            'district': 'District',
            'registered': 'Registered Students',
            'activation_rate': 'Activation Rate (%)',
            'al_trend': 'Active Learners Trend (W4-W1)'
        }))
        
        st.markdown("---")
        st.markdown("### 📋 Recommendations & Actions")
        actions = [
            "**1. Escalate to Critical Districts**: Instantly assign dedicated regional coordinators to conduct immediate visits to the critical districts highlighted above.",
            "**2. Best-Practice Knowledge Share**: Set up cross-district mentorship programs. Have star districts (e.g., D47, D25) share their deployment strategies with Low/Medium tier districts.",
            "**3. Investigate the Week 3 Dip**: Perform a root-cause investigation regarding the statewide drop in Active Learners during W3 (check for local holidays, server/connectivity disruptions, or teacher absence).",
            "**4. Target Low-Tier Engagement Depth**: Implement specialized micro-incentives or guided weekly learning path goals for Low-tier districts to help convert Active Learners into Very Active ones.",
            "**5. Advanced Content Strategy**: Push more advanced curriculum models in High-tier districts to capitalize on their strong activation rates and boost the percentage of Very Active students.",
            "**6. Main Milestone**: Direct target next month: Push state activation rate above **55%** and lower the number of critical districts to **under 10**."
        ]
        for action in actions:
            st.markdown(action)

