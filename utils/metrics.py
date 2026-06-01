import pandas as pd
import numpy as np

def calculate_capacity_metrics(df: pd.DataFrame, rolling_window_short: int = 7, rolling_window_long: int = 14) -> pd.DataFrame:
    """
    Computes healthcare capacity and care load metrics over the time-series.
    """
    df_metrics = df.copy()
    
    # 1. Total System Load (Active care load across both CBP custody and HHS care)
    df_metrics['Total System Load'] = df_metrics['Children in CBP custody'] + df_metrics['Children in HHS Care']
    
    # 2. Net Daily Intake (Inflow into HHS care minus outflow/placements out of HHS care)
    df_metrics['Net Daily Intake'] = df_metrics['Children transferred out of CBP custody'] - df_metrics['Children discharged from HHS Care']
    
    # 3. Care Load Growth Rate (Day-over-day percentage change in Total System Load)
    df_metrics['Care Load Growth Rate'] = df_metrics['Total System Load'].pct_change() * 100
    df_metrics['Care Load Growth Rate'] = df_metrics['Care Load Growth Rate'].fillna(0.0)
    
    # 4. Discharge Offset Ratio (HHS discharges divided by transfers into HHS)
    # If transfers out of CBP is 0, we handle it based on discharges:
    # If discharges is also 0, ratio is 1.0 (balanced). If discharges > 0, ratio is high (e.g. infinity or NaN, let's cap it or handle cleanly)
    def compute_offset_ratio(row):
        transfers = row['Children transferred out of CBP custody']
        discharges = row['Children discharged from HHS Care']
        if transfers == 0:
            return 1.0 if discharges == 0 else float(discharges) # return discharge count as ratio multiplier if 0 inflow
        return discharges / transfers
        
    df_metrics['Discharge Offset Ratio'] = df_metrics.apply(compute_offset_ratio, axis=1)
    
    # 5. Backlog Accumulation Rate (Sustained care pressure, computed as a rolling sum of Net Daily Intake)
    df_metrics['Backlog Accumulation Rate'] = df_metrics['Net Daily Intake'].rolling(window=rolling_window_long, min_periods=1).sum()
    
    # 6. Backlog Indicator (Sustained positive net intake over time, e.g. 5+ consecutive days of net intake > 0)
    net_positive = (df_metrics['Net Daily Intake'] > 0).astype(int)
    # Cumulative sum resets when net intake <= 0
    consecutive_positive = net_positive.groupby((net_positive == 0).cumsum()).cumsum()
    df_metrics['Consecutive Positive Net Intake Days'] = consecutive_positive
    df_metrics['Backlog Indicator'] = df_metrics['Consecutive Positive Net Intake Days'] >= 5
    
    # 7. Care Load Volatility Index (30-day rolling standard deviation of Day-over-Day growth rate)
    df_metrics['Care Load Volatility Index'] = df_metrics['Care Load Growth Rate'].rolling(window=30, min_periods=1).std().fillna(0.0)
    
    # 8. Rolling Averages for core values
    df_metrics[f'Total System Load {rolling_window_short}d Avg'] = df_metrics['Total System Load'].rolling(window=rolling_window_short, min_periods=1).mean()
    df_metrics[f'Total System Load {rolling_window_long}d Avg'] = df_metrics['Total System Load'].rolling(window=rolling_window_long, min_periods=1).mean()
    
    df_metrics[f'Net Daily Intake {rolling_window_short}d Avg'] = df_metrics['Net Daily Intake'].rolling(window=rolling_window_short, min_periods=1).mean()
    df_metrics[f'Net Daily Intake {rolling_window_long}d Avg'] = df_metrics['Net Daily Intake'].rolling(window=rolling_window_long, min_periods=1).mean()
    
    df_metrics[f'Discharge Offset {rolling_window_short}d Avg'] = df_metrics['Discharge Offset Ratio'].rolling(window=rolling_window_short, min_periods=1).mean()
    
    return df_metrics

def detect_strain_relief_windows(df_metrics: pd.DataFrame, strain_pct: float = 90.0, relief_pct: float = 10.0) -> pd.DataFrame:
    """
    Identifies windows of extreme capacity strain and capacity relief.
    - Capacity Strain: Total System Load is in the top percentile (e.g. 90th percentile).
    - Capacity Relief: Total System Load is in the bottom percentile (e.g. 10th percentile).
    """
    df_audit = df_metrics.copy()
    
    # Compute threshold levels
    strain_threshold = np.percentile(df_audit['Total System Load'], strain_pct)
    relief_threshold = np.percentile(df_audit['Total System Load'], relief_pct)
    
    df_audit['Capacity Strain Flag'] = df_audit['Total System Load'] >= strain_threshold
    df_audit['Capacity Relief Flag'] = df_audit['Total System Load'] <= relief_threshold
    
    # Track sustained strain windows (prolonged strain)
    strain_series = df_audit['Capacity Strain Flag'].astype(int)
    df_audit['Consecutive Strain Days'] = strain_series.groupby((strain_series == 0).cumsum()).cumsum()
    df_audit['Prolonged Strain Window'] = df_audit['Consecutive Strain Days'] >= 7
    
    return df_audit

def get_kpi_summary_latest(df_metrics: pd.DataFrame) -> dict:
    """
    Extracts the latest operational KPI summary values from the preprocessed dataframe.
    """
    if len(df_metrics) == 0:
        return {}
        
    latest_row = df_metrics.iloc[-1]
    
    # Calculate historical averages for comparison
    avg_total_load = df_metrics['Total System Load'].mean()
    avg_net_intake = df_metrics['Net Daily Intake'].mean()
    avg_offset_ratio = df_metrics['Discharge Offset Ratio'].mean()
    avg_volatility = df_metrics['Care Load Volatility Index'].mean()
    
    kpi_summary = {
        'date': latest_row['Date'].strftime('%Y-%m-%d'),
        'total_children_under_care': int(latest_row['Total System Load']),
        'total_children_under_care_avg': int(avg_total_load),
        'children_in_cbp_custody': int(latest_row['Children in CBP custody']),
        'children_in_hhs_care': int(latest_row['Children in HHS Care']),
        
        'net_intake_pressure': float(latest_row['Net Daily Intake']),
        'net_intake_pressure_avg': float(avg_net_intake),
        'net_intake_7d_avg': float(latest_row['Net Daily Intake 7d Avg']),
        
        'backlog_accumulation_rate_14d': float(latest_row['Backlog Accumulation Rate']),
        'backlog_indicator_active': bool(latest_row['Backlog Indicator']),
        'consecutive_positive_days': int(latest_row['Consecutive Positive Net Intake Days']),
        
        'discharge_offset_ratio': float(latest_row['Discharge Offset Ratio']),
        'discharge_offset_ratio_avg': float(avg_offset_ratio),
        'discharge_offset_7d_avg': float(latest_row['Discharge Offset 7d Avg']),
        
        'care_load_volatility_index': float(latest_row['Care Load Volatility Index']),
        'care_load_volatility_index_avg': float(avg_volatility),
        'care_load_growth_rate': float(latest_row['Care Load Growth Rate']),
        
        'capacity_strain_active': bool(latest_row.get('Capacity Strain Flag', False)),
        'capacity_relief_active': bool(latest_row.get('Capacity Relief Flag', False))
    }
    return kpi_summary
