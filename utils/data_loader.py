import pandas as pd
import numpy as np
import os

def load_uac_data(csv_path: str = None) -> pd.DataFrame:
    """
    Loads the raw UAC program data from the CSV file.
    Normalizes column names, strips whitespaces, and returns raw data.
    """
    if csv_path is None:
        csv_path = r"c:\Users\ab471\Downloads\excelsheet\HHS_Unaccompanied_Alien_Children_Program.csv"
        
    if not os.path.exists(csv_path):
        raise FileNotFoundError(f"UAC CSV file not found at: {csv_path}")
        
    df = pd.read_csv(csv_path)
    
    # Clean column names (strip whitespace and special characters)
    df.columns = [c.strip() for c in df.columns]
    
    # Drop rows that are completely null
    df = df.dropna(how='all')
    
    return df

def clean_and_parse_data(df: pd.DataFrame) -> pd.DataFrame:
    """
    Normalizes numeric types, strips commas, parses Date to datetime,
    sorts chronologically, and removes records with invalid dates.
    """
    df_clean = df.copy()
    
    # Cast date
    df_clean['Date'] = pd.to_datetime(df_clean['Date'].astype(str).str.strip(), errors='coerce')
    df_clean = df_clean.dropna(subset=['Date'])
    
    # Clean numeric columns (remove commas, strip, and parse to float)
    numeric_cols = [
        'Children apprehended and placed in CBP custody*',
        'Children in CBP custody',
        'Children transferred out of CBP custody',
        'Children in HHS Care',
        'Children discharged from HHS Care'
    ]
    
    for col in numeric_cols:
        if col in df_clean.columns:
            df_clean[col] = df_clean[col].astype(str).str.replace(',', '').str.strip()
            df_clean[col] = pd.to_numeric(df_clean[col], errors='coerce')
            
    df_clean = df_clean.sort_values('Date').reset_index(drop=True)
    return df_clean

def check_logical_constraints(df: pd.DataFrame) -> pd.DataFrame:
    """
    Audits the dataset for logical constraint violations and appends boolean validation flags:
    - 'violation_cbp_transfer': True if Children transferred out of CBP > CBP Custody + Apprehended
    - 'violation_hhs_discharge': True if Children discharged > HHS Care
    - 'templated_cbp_anomaly': True if the CBP values are exactly (Apprehended=25, Custody=66, Transfers=94), which indicates a repeating template anomaly.
    """
    df_audit = df.copy()
    
    # CBP flow transfer constraint: transfers out <= custody active + apprehended (inflow)
    # Using a minor tolerance of +0.0 to detect any mathematically impossible transfer rates
    df_audit['violation_cbp_transfer'] = df_audit['Children transferred out of CBP custody'] > (
        df_audit['Children in CBP custody'] + df_audit['Children apprehended and placed in CBP custody*']
    )
    
    # HHS discharge constraint: discharges <= active care
    df_audit['violation_hhs_discharge'] = df_audit['Children discharged from HHS Care'] > df_audit['Children in HHS Care']
    
    # Templated placeholder anomaly detection (exact CBP values of 25 Apprehended, 66 Custody, 94 Transfers)
    df_audit['templated_cbp_anomaly'] = (
        (df_audit['Children apprehended and placed in CBP custody*'] == 25.0) &
        (df_audit['Children in CBP custody'] == 66.0) &
        (df_audit['Children transferred out of CBP custody'] == 94.0)
    )
    
    return df_audit

def generate_daily_timeseries(df: pd.DataFrame, fill_strategy: str = 'interpolate') -> pd.DataFrame:
    """
    Reindexes the data to a complete daily calendar, and fills reporting gaps
    using the specified strategy:
    - 'interpolate': Linear interpolation of all columns.
    - 'ffill': Forward fill (carry forward the last reported values).
    - 'zero': Fill gaps with 0.0.
    - 'drop' (or None): No filling, returns raw parsed dates.
    """
    if fill_strategy == 'drop' or fill_strategy is None:
        # Keep only days present in raw records
        return df.copy()
        
    df_ts = df.copy()
    
    # Set Date as index
    df_ts = df_ts.set_index('Date')
    
    # Create complete calendar date range
    full_date_range = pd.date_range(start=df_ts.index.min(), end=df_ts.index.max(), freq='D')
    
    # Reindex
    df_ts = df_ts.reindex(full_date_range)
    df_ts.index.name = 'Date'
    df_ts = df_ts.reset_index()
    
    # List of columns to fill
    numeric_cols = [
        'Children apprehended and placed in CBP custody*',
        'Children in CBP custody',
        'Children transferred out of CBP custody',
        'Children in HHS Care',
        'Children discharged from HHS Care'
    ]
    
    if fill_strategy == 'interpolate':
        # Linearly interpolate numeric columns, round to nearest integer for counts
        for col in numeric_cols:
            df_ts[col] = df_ts[col].interpolate(method='linear').round()
            # Handle boundary NaNs (like start of dataset) using bfill
            df_ts[col] = df_ts[col].bfill()
            
    elif fill_strategy == 'ffill':
        # Carry forward active load and flow counts
        for col in numeric_cols:
            df_ts[col] = df_ts[col].ffill().bfill().round()
            
    elif fill_strategy == 'zero':
        # Replace reporting gaps with zero (good for flow counts but highly volatile for active care loads)
        for col in numeric_cols:
            df_ts[col] = df_ts[col].fillna(0.0).round()
            
    # For audit flags, forward fill the nearest boolean status
    audit_flags = ['violation_cbp_transfer', 'violation_hhs_discharge', 'templated_cbp_anomaly']
    for flag in audit_flags:
        if flag in df_ts.columns:
            df_ts[flag] = df_ts[flag].fillna(False)
            
    return df_ts

def get_data_quality_summary(df_audited: pd.DataFrame, total_calendar_days: int) -> dict:
    """
    Computes summary metrics for data quality and validation auditing.
    """
    total_records = len(df_audited)
    missing_records = total_calendar_days - total_records
    
    cbp_violations = df_audited['violation_cbp_transfer'].sum()
    hhs_violations = df_audited['violation_hhs_discharge'].sum()
    templated_anomalies = df_audited['templated_cbp_anomaly'].sum()
    
    summary = {
        'total_calendar_days': total_calendar_days,
        'reported_days': total_records,
        'missing_days': missing_records,
        'reporting_completeness_pct': (total_records / total_calendar_days) * 100 if total_calendar_days > 0 else 0,
        'cbp_transfer_violations_count': int(cbp_violations),
        'hhs_discharge_violations_count': int(hhs_violations),
        'templated_cbp_anomalies_count': int(templated_anomalies),
        'data_health_score': max(0.0, 100.0 - (missing_records / total_calendar_days * 50) - (cbp_violations * 10) - (hhs_violations * 15))
    }
    return summary

def get_processed_pipeline(csv_path: str = None, fill_strategy: str = 'interpolate') -> tuple:
    """
    Orchestrates the entire data ingestion, parsing, auditing, and gap-filling pipeline.
    Returns:
        (df_pipeline, quality_summary)
    """
    raw_df = load_uac_data(csv_path)
    clean_df = clean_and_parse_data(raw_df)
    audited_df = check_logical_constraints(clean_df)
    
    # Calculate calendar stats
    min_date = audited_df['Date'].min()
    max_date = audited_df['Date'].max()
    total_calendar_days = (max_date - min_date).days + 1
    
    quality_summary = get_data_quality_summary(audited_df, total_calendar_days)
    
    # Generate continuous time-series
    df_pipeline = generate_daily_timeseries(audited_df, fill_strategy)
    
    return df_pipeline, quality_summary
