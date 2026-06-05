import pandas as pd, numpy as np, sys
sys.stdout.reconfigure(encoding='utf-8')
df = pd.read_csv(r'D:\Hackathons\Bank of India\DataSet.csv')
bpf = ['F115','F321','F527','F531','F670','F1692','F2082','F2122','F2582','F2678','F2737','F2956','F3043','F3836','F3887','F3894']
print("--- Blueprint Feature Correlations with Target F3924 ---")
for c in bpf:
    if c in df.columns and df[c].dtype != 'object':
        corr = df[c].corr(df['F3924'])
        if not np.isnan(corr):
            bar = "█" * int(abs(corr) * 50)
            sign = "+" if corr > 0 else "-"
            print(f"  {c:>8}: {sign}{abs(corr):.4f} {bar}")

# Also show categorical features
print("\n--- Categorical Feature Profiles ---")
cats = ['F3889','F3891']
for c in cats:
    if c in df.columns:
        print(f"  {c}: {list(df[c].dropna().unique())}")
