import pandas as pd
import numpy as np

# Load dataset
csv_path = r"c:\Users\ab471\Downloads\excelsheet\HHS_Unaccompanied_Alien_Children_Program.csv"
df = pd.read_csv(csv_path)

# Clean column names
df.columns = [c.strip() for c in df.columns]

# Drop completely empty rows
df = df.dropna(how='all')

# Parse numeric columns
numeric_cols = [
    'Children apprehended and placed in CBP custody*',
    'Children in CBP custody',
    'Children transferred out of CBP custody',
    'Children in HHS Care',
    'Children discharged from HHS Care'
]
for col in numeric_cols:
    df[col] = df[col].astype(str).str.replace(',', '').str.strip()
    df[col] = pd.to_numeric(df[col], errors='coerce')

df['Date'] = pd.to_datetime(df['Date'].astype(str).str.strip(), errors='coerce')
df = df.dropna(subset=['Date'])
df = df.sort_values('Date').reset_index(drop=True)

# 1. Print the logical constraint violations in detail
print("--- LOGICAL VIOLATIONS (Transfers out of CBP > CBP Custody + Apprehended) ---")
# Wait, transfers out is flow volume in a day, CBP custody is active custody at report time.
# Let's check rows where Children transferred out of CBP custody > Children in CBP custody + Children apprehended
violations_cbp = df[df['Children transferred out of CBP custody'] > (df['Children in CBP custody'] + df['Children apprehended and placed in CBP custody*'])]
print(violations_cbp[['Date'] + numeric_cols])

print("\n--- DETAILED LOOK AT DATA GAPS ---")
# Analyze consecutive days missing
all_dates = pd.date_range(start=df['Date'].min(), end=df['Date'].max(), freq='D')
df_indexed = df.set_index('Date').reindex(all_dates)
df_indexed['is_missing'] = df_indexed[numeric_cols[0]].isnull()

# Calculate consecutive missing days
df_indexed['missing_group'] = (~df_indexed['is_missing']).cumsum()
missing_streaks = df_indexed[df_indexed['is_missing']].groupby('missing_group').size()
print(f"Max consecutive missing days: {missing_streaks.max()}")
print(f"Average streak of missing days: {missing_streaks.mean():.2f}")
print(f"Number of streaks: {len(missing_streaks)}")

# 2. Check the dates where HHS discharges > HHS Care (if any)
violations_hhs = df[df['Children discharged from HHS Care'] > df['Children in HHS Care']]
print(f"\nviolations HHS: {len(violations_hhs)}")

print("\n--- PEARSON CORRELATION MATRIX ---")
print(df[numeric_cols].corr())

print("\n--- SAMPLE RAW DATA GAPS AROUND MISSING DATES ---")
print(df.head(10))
