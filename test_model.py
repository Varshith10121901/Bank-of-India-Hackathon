import pandas as pd
import numpy as np
import time
import warnings
import os
import joblib

from sklearn.preprocessing import LabelEncoder, StandardScaler
from sklearn.impute import SimpleImputer
from sklearn.model_selection import train_test_split
from sklearn.metrics import classification_report, roc_auc_score, average_precision_score, confusion_matrix
from sklearn.ensemble import IsolationForest, RandomForestClassifier
from xgboost import XGBClassifier
from imblearn.over_sampling import SMOTE

warnings.filterwarnings("ignore")

def log(msg):
    print(f"[{time.strftime('%H:%M:%S')}] {msg}", flush=True)

def main():
    log("Loading CSV...")
    df = pd.read_csv(r"D:\Hackathons\Bank of India\DataSet.csv")
    log(f"Loaded shape: {df.shape}")

    if 'Unnamed: 0' in df.columns:
        df.drop(columns=['Unnamed: 0'], inplace=True)
        log("Dropped Unnamed: 0")

    TARGET = 'F3924'
    if TARGET not in df.columns:
        raise ValueError(f"Target column {TARGET} not found. Available tail cols: {df.columns[-10:].tolist()}")

    log("Separating target from features...")
    y = df[TARGET].copy()
    X = df.drop(columns=[TARGET]).copy()
    log(f"Feature shape before cleaning: {X.shape}; target positives: {int(y.sum())}")

    log("Dropping >95% null columns...")
    null_cols = X.columns[X.isnull().mean() > 0.95].tolist()
    X.drop(columns=null_cols, inplace=True)
    log(f"Dropped {len(null_cols)} null-heavy columns; shape now {X.shape}")

    log("Dropping zero-variance columns...")
    zero_var_cols = [col for col in X.columns if X[col].nunique(dropna=True) <= 1]
    X.drop(columns=zero_var_cols, inplace=True)
    log(f"Dropped {len(zero_var_cols)} zero-variance columns; shape now {X.shape}")

    log("Dropping near-zero-variance columns (>98% same value)...")
    nzv_cols = []
    for i, col in enumerate(X.columns, 1):
        vc = X[col].value_counts(normalize=True, dropna=True)
        if len(vc) > 0 and vc.iloc[0] > 0.98:
            nzv_cols.append(col)
    X.drop(columns=nzv_cols, inplace=True)
    log(f"Dropped {len(nzv_cols)} NZV columns; shape now {X.shape}")

    if 'F2230' in X.columns:
        log("Parsing F2230 date-like column...")
        month_map = {'Jan':1,'Feb':2,'Mar':3,'Apr':4,'May':5,'Jun':6,
                     'Jul':7,'Aug':8,'Sep':9,'Oct':10,'Nov':11,'Dec':12}
        X['txn_month'] = X['F2230'].astype(str).str[:3].map(month_map)
        X['txn_year'] = pd.to_numeric(X['F2230'].astype(str).str[3:], errors='coerce') + 2000
        X.drop(columns=['F2230'], inplace=True)
        log("Created txn_month and txn_year")

    obj_cols = X.select_dtypes(include='object').columns.tolist()
    log(f"Encoding categorical columns: {obj_cols}")
    for col in obj_cols:
        le = LabelEncoder()
        X[col] = le.fit_transform(X[col].astype(str))

    log("Imputing missing values with median...")
    imputer = SimpleImputer(strategy='median')
    X_imp = pd.DataFrame(imputer.fit_transform(X), columns=X.columns)
    log(f"Imputation done. Shape: {X_imp.shape}")

    log("Scaling features...")
    scaler = StandardScaler()
    X_scaled = scaler.fit_transform(X_imp)
    log("Scaling complete")

    # Keep a copy of scaled X and y for the real/imbalanced split evaluation
    X_scaled_df = pd.DataFrame(X_scaled, columns=X.columns)

    log("Applying SMOTE...")
    sm = SMOTE(sampling_strategy=0.3, k_neighbors=5, random_state=42)
    X_res, y_res = sm.fit_resample(X_scaled, y)
    log(f"After SMOTE -> legit: {(y_res==0).sum()}, positive: {(y_res==1).sum()}")

    log("Train/test split for SMOTE-balanced data...")
    X_train_res, X_test_res, y_train_res, y_test_res = train_test_split(
        X_res, y_res, test_size=0.2, stratify=y_res, random_state=42
    )
    log(f"SMOTE Train shape: {X_train_res.shape}, Test shape: {X_test_res.shape}")

    log("Training XGBoost...")
    xgb = XGBClassifier(
        n_estimators=300,
        max_depth=5,
        learning_rate=0.05,
        subsample=0.8,
        colsample_bytree=0.6,
        min_child_weight=5,
        gamma=1,
        reg_alpha=0.1,
        reg_lambda=1.5,
        eval_metric='aucpr',
        random_state=42
    )
    xgb.fit(X_train_res, y_train_res, verbose=False)
    log("XGBoost done")

    log("Training RandomForest...")
    rf = RandomForestClassifier(
        n_estimators=200,
        max_depth=8,
        class_weight={0: 1, 1: 20},
        max_features='sqrt',
        random_state=42,
        n_jobs=-1
    )
    rf.fit(X_train_res, y_train_res)
    log("RandomForest done")

    log("Training IsolationForest...")
    iso = IsolationForest(
        n_estimators=200,
        contamination=0.009,
        random_state=42
    )
    iso.fit(X_train_res)
    log("IsolationForest done")

    # ----------------- EVALUATION ON SMOTE-BALANCED TEST SET -----------------
    log("Evaluating on SMOTE-Balanced test split...")
    xgb_score_res = xgb.predict_proba(X_test_res)[:, 1]
    rf_score_res = rf.predict_proba(X_test_res)[:, 1]
    iso_raw_res = iso.decision_function(X_test_res)
    iso_norm_res = (iso_raw_res.max() - iso_raw_res) / (iso_raw_res.max() - iso_raw_res.min() + 1e-9)

    ensemble_score_res = 0.45 * xgb_score_res + 0.30 * rf_score_res + 0.25 * iso_norm_res
    ensemble_pred_res = (ensemble_score_res >= 0.35).astype(int)

    print("\n" + "="*60)
    print("SMOTE-BALANCED TEST SET RESULTS")
    print("="*60)
    print("ROC-AUC :", roc_auc_score(y_test_res, ensemble_score_res))
    print("PR-AUC  :", average_precision_score(y_test_res, ensemble_score_res))
    print("\nClassification Report:")
    print(classification_report(y_test_res, ensemble_pred_res))
    print("Confusion Matrix:")
    print(confusion_matrix(y_test_res, ensemble_pred_res))

    # ----------------- EVALUATION ON REAL (NO SMOTE) TEST SET -----------------
    log("\nEvaluating on Real (No SMOTE) test split...")
    # Do train_test_split on the original clean features/labels (using same random state = 42)
    X_train_raw, X_test_raw, y_train_raw, y_test_raw = train_test_split(
        X_scaled_df, y, test_size=0.2, random_state=42
    )

    xgb_score_raw = xgb.predict_proba(X_test_raw.values)[:, 1]
    rf_score_raw = rf.predict_proba(X_test_raw.values)[:, 1]
    iso_raw_raw = iso.decision_function(X_test_raw.values)
    iso_norm_raw = (iso_raw_raw.max() - iso_raw_raw) / (iso_raw_raw.max() - iso_raw_raw.min() + 1e-9)

    ensemble_score_raw = 0.45 * xgb_score_raw + 0.30 * rf_score_raw + 0.25 * iso_norm_raw
    ensemble_pred_raw = (ensemble_score_raw >= 0.35).astype(int)

    print("\n" + "="*60)
    print("REAL (NO SMOTE) REAL DATA TEST SET RESULTS")
    print("="*60)
    print("ROC-AUC :", roc_auc_score(y_test_raw, ensemble_score_raw))
    print("PR-AUC  :", average_precision_score(y_test_raw, ensemble_score_raw))
    print("\nClassification Report:")
    print(classification_report(y_test_raw, ensemble_pred_raw, target_names=['Legit', 'ALERT']))
    print("Confusion Matrix:")
    print(confusion_matrix(y_test_raw, ensemble_pred_raw))

if __name__ == "__main__":
    main()
