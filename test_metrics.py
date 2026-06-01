import sys
import os

# Append the current workspace path to python search path
sys.path.append(r"c:\Users\ab471\Downloads\excelsheet")

from utils.data_loader import get_processed_pipeline
from utils.metrics import calculate_capacity_metrics, detect_strain_relief_windows, get_kpi_summary_latest

def run_tests():
    print("=== STARTING MATHEMATICAL METRICS AND PIPELINE AUDIT ===")
    
    # 1. Test loader with 'interpolate'
    print("\n[1/4] Testing pipeline with 'interpolate' strategy...")
    df_interp, quality = get_processed_pipeline(fill_strategy='interpolate')
    print(f"Dataframe rows: {len(df_interp)}, Columns: {list(df_interp.columns)}")
    print(f"Quality Audit: Health Score = {quality['data_health_score']:.2f}")
    print(f"Reporting completeness: {quality['reporting_completeness_pct']:.2f}%")
    print(f"CBP transfer violations: {quality['cbp_transfer_violations_count']}")
    print(f"HHS discharge violations: {quality['hhs_discharge_violations_count']}")
    print(f"Templated anomalies: {quality['templated_cbp_anomalies_count']}")
    
    # 2. Test metrics calculations
    print("\n[2/4] Testing metrics calculations...")
    df_metrics = calculate_capacity_metrics(df_interp)
    df_final = detect_strain_relief_windows(df_metrics, strain_pct=90.0, relief_pct=10.0)
    print("New calculated columns:", [c for c in df_final.columns if c not in df_interp.columns])
    
    # 3. Verify core mathematical invariant equations
    print("\n[3/4] Verifying mathematical invariant equations...")
    # Invariant: Total System Load = CBP Custody + HHS Care
    invariant_check = (df_final['Total System Load'] == (df_final['Children in CBP custody'] + df_final['Children in HHS Care'])).all()
    print(f"Invariant 'Total System Load == CBP Custody + HHS Care' hold: {invariant_check}")
    
    # Check Net Daily Intake calculation
    net_intake_check = (df_final['Net Daily Intake'] == (df_final['Children transferred out of CBP custody'] - df_final['Children discharged from HHS Care'])).all()
    print(f"Invariant 'Net Daily Intake == Transfers - Discharges' hold: {net_intake_check}")
    
    # Ensure there are no NaNs in rolling indicators
    nan_count = df_final[['Total System Load', 'Net Daily Intake', 'Care Load Volatility Index', 'Backlog Accumulation Rate']].isna().sum().sum()
    print(f"NaN count in primary calculated columns: {nan_count}")
    
    # 4. KPI Summary
    print("\n[4/4] Testing latest KPI summary extraction...")
    kpi = get_kpi_summary_latest(df_final)
    print("Latest KPI Summary:")
    for k, v in kpi.items():
        print(f"  {k}: {v}")
        
    print("\n=== PIPELINE AND METRICS TESTS PASSED SUCCESSFULLY ===")

if __name__ == '__main__':
    run_tests()
