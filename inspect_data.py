import pandas as pd
import numpy as np

# Load the dataset
csv_path = r"c:\Users\ab471\Downloads\excelsheet\HHS_Unaccompanied_Alien_Children_Program.csv"
df = pd.read_csv(csv_path)

print("Original data shape:", df.shape)
print("\nFirst 5 rows:")
print(df.head())

# Clean columns and rows
# Strip whitespaces from column names
df.columns = [c.strip() for c in df.columns]
print("\nCleaned columns:", df.columns)

# Drop rows that are completely empty
df_cleaned = df.dropna(how='all')
print("Shape after dropping empty rows:", df_cleaned.shape)

# Let's inspect the remaining rows
# Check for null values
print("\nNull values count:")
print(df_cleaned.isnull().sum())

# Display data types
print("\nData types:")
print(df_cleaned.dtypes)

# Convert fields to clean numeric
numeric_cols = [
    'Children apprehended and placed in CBP custody*',
    'Children in CBP custody',
    'Children transferred out of CBP custody',
    'Children in HHS Care',
    'Children discharged from HHS Care'
]

for col in numeric_cols:
    if col in df_cleaned.columns:
        # Remove commas and convert to numeric
        df_cleaned[col] = df_cleaned[col].astype(str).str.replace(',', '').str.strip()
        df_cleaned[col] = pd.to_numeric(df_cleaned[col], errors='coerce')

# Convert Date to datetime
df_cleaned['Date'] = pd.to_datetime(df_cleaned['Date'].astype(str).str.strip(), errors='coerce')

# Drop rows where Date is null
df_cleaned = df_cleaned.dropna(subset=['Date'])
df_cleaned = df_cleaned.sort_values('Date').reset_index(drop=True)

print("\nData shape after cleaning and parsing types:", df_cleaned.shape)
print("Date range:", df_cleaned['Date'].min(), "to", df_cleaned['Date'].max())

print("\nSummary Statistics:")
print(df_cleaned.describe())

# Check for duplicates or missing dates in index
all_dates = pd.date_range(start=df_cleaned['Date'].min(), end=df_cleaned['Date'].max(), freq='D')
missing_dates = all_dates.difference(df_cleaned['Date'])
print(f"\nTotal expected days: {len(all_dates)}")
print(f"Total actual days in dataset: {df_cleaned['Date'].nunique()}")
print(f"Number of missing dates in time-series index: {len(missing_dates)}")

# Validate logical constraints
# 1. Children transferred out of CBP custody <= Children in CBP custody?
# Note: "Children in CBP custody" is active load, "transferred out" is flow volume.
# Let's check constraint validations:
# transfers <= CBP custody (Wait, is this transfers out of CBP custody <= Children in CBP custody + apprehended? Let's check: transfers out of CBP custody vs CBP custody)
# discharges <= HHS care
print("\nLogical constraint violations count:")
print("CBP custody < 0:", (df_cleaned['Children in CBP custody'] < 0).sum())
print("HHS Care < 0:", (df_cleaned['Children in HHS Care'] < 0).sum())
print("Transfers out of CBP > CBP Custody + Apprehended:", 
      (df_cleaned['Children transferred out of CBP custody'] > (df_cleaned['Children in CBP custody'] + df_cleaned['Children apprehended and placed in CBP custody*'])).sum())
print("Discharges > HHS Care:", (df_cleaned['Children discharged from HHS Care'] > df_cleaned['Children in HHS Care']).sum())
