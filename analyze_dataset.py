import pandas as pd
import numpy as np
import sys

sys.stdout.reconfigure(encoding='utf-8')

csv_path = r"D:\Hackathons\Bank of India\DataSet.csv"
df = pd.read_csv(csv_path)

print("=" * 60)
print("DATASET STRUCTURAL ANALYSIS")
print("=" * 60)

print(f"\nShape: {df.shape[0]} rows x {df.shape[1]} columns")
print(f"Memory Usage: {df.memory_usage(deep=True).sum() / 1024**2:.1f} MB")

# Target variable
TARGET = 'F3924'
print(f"\n--- Target Variable: {TARGET} ---")
print(df[TARGET].value_counts())
print(f"Fraud Rate: {df[TARGET].mean() * 100:.2f}%")
print(f"Class Imbalance Ratio: 1:{int((df[TARGET]==0).sum() / max(1,(df[TARGET]==1).sum()))}")

# Data types
print(f"\n--- Data Type Distribution ---")
print(df.dtypes.value_counts())

# Object (categorical) columns
obj_cols = df.select_dtypes(include='object').columns.tolist()
print(f"\n--- Categorical Columns ({len(obj_cols)}) ---")
for col in obj_cols:
    unique_vals = df[col].dropna().unique()[:8]
    print(f"  {col}: nunique={df[col].nunique()}, samples={list(unique_vals)}")

# Null analysis
null_pct = df.isnull().mean()
high_null = null_pct[null_pct > 0.5]
print(f"\n--- Nulls Summary ---")
print(f"Columns with >50% nulls: {len(high_null)}")
print(f"Columns with >95% nulls: {len(null_pct[null_pct > 0.95])}")
print(f"Columns with 0 nulls: {len(null_pct[null_pct == 0])}")
print(f"Total null cells: {df.isnull().sum().sum()}")

# Blueprint target features analysis
blueprint_features = ['F115', 'F321', 'F527', 'F531', 'F670', 'F1692', 'F2082', 'F2122', 
                      'F2582', 'F2678', 'F2737', 'F2956', 'F3043', 'F3836', 'F3887', 
                      'F3889', 'F3891', 'F3894']
print(f"\n--- Blueprint-Designated Features ({len(blueprint_features)}) ---")
for col in blueprint_features:
    if col in df.columns:
        dtype = df[col].dtype
        nulls = df[col].isnull().sum()
        nunique = df[col].nunique()
        if dtype in ['object', 'str', 'category'] or pd.api.types.is_string_dtype(df[col]):
            samples = df[col].dropna().unique()[:5].tolist()
        else:
            mn = df[col].min()
            mx = df[col].max()
            med = df[col].median()
            samples = f"min={mn}, median={med}, max={mx}"
        print(f"  {col}: dtype={dtype}, nulls={nulls}, nunique={nunique}, stats={samples}")

# Zero-variance columns
zero_var = [col for col in df.columns if df[col].nunique(dropna=True) <= 1]
print(f"\n--- Zero-Variance Columns: {len(zero_var)} ---")

# Near-zero-variance columns (>98% same value)
nzv = []
for col in df.columns:
    vc = df[col].value_counts(normalize=True, dropna=True)
    if len(vc) > 0 and vc.iloc[0] > 0.98:
        nzv.append(col)
print(f"Near-Zero-Variance Columns (>98% same value): {len(nzv)}")

# Feature count after cleaning
usable = df.shape[1] - 1 - len(zero_var) - len(nzv)  # minus target, zero-var, nzv
print(f"\nEstimated Usable Features After Cleaning: ~{usable}")

print(f"\n--- Blueprint Feature Correlations with Target ---")
for col in blueprint_features:
    if col in df.columns and pd.api.types.is_numeric_dtype(df[col]):
        corr = df[col].corr(df[TARGET])
        if not np.isnan(corr):
            bar = "█" * int(abs(corr) * 50)
            sign = "+" if corr > 0 else "-"
            print(f"  {col:>8}: {sign}{abs(corr):.4f} {bar}")
