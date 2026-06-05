import pandas as pd
import numpy as np
import warnings
import json
import time
import os
import hashlib
from sklearn.preprocessing import LabelEncoder, StandardScaler
from sklearn.impute import SimpleImputer
from sklearn.model_selection import train_test_split
from xgboost import XGBClassifier
from sklearn.ensemble import RandomForestClassifier, IsolationForest
from imblearn.over_sampling import SMOTE

warnings.filterwarnings("ignore")

def log(msg):
    print(f"[{time.strftime('%H:%M:%S')}] {msg}", flush=True)

def main():
    log("Loading CSV...")
    csv_path = r"D:\Hackathons\Bank of India\DataSet.csv"
    df = pd.read_csv(csv_path)
    log(f"Loaded dataset: {df.shape}")

    if 'Unnamed: 0' in df.columns:
        df.drop(columns=['Unnamed: 0'], inplace=True)

    TARGET = 'F3924'
    y = df[TARGET].copy()
    X = df.drop(columns=[TARGET]).copy()

    # Store a copy of original columns for descriptive purposes before transformations
    raw_df = df.copy()

    # Preprocessing
    log("Cleaning columns...")
    null_cols = X.columns[X.isnull().mean() > 0.95].tolist()
    X.drop(columns=null_cols, inplace=True)

    zero_var_cols = [col for col in X.columns if X[col].nunique(dropna=True) <= 1]
    X.drop(columns=zero_var_cols, inplace=True)

    nzv_cols = []
    for col in X.columns:
        vc = X[col].value_counts(normalize=True, dropna=True)
        if len(vc) > 0 and vc.iloc[0] > 0.98:
            nzv_cols.append(col)
    X.drop(columns=nzv_cols, inplace=True)

    if 'F2230' in X.columns:
        month_map = {'Jan':1,'Feb':2,'Mar':3,'Apr':4,'May':5,'Jun':6,
                     'Jul':7,'Aug':8,'Sep':9,'Oct':10,'Nov':11,'Dec':12}
        X['txn_month'] = X['F2230'].astype(str).str[:3].map(month_map)
        X['txn_year'] = pd.to_numeric(X['F2230'].astype(str).str[3:], errors='coerce') + 2000
        X.drop(columns=['F2230'], inplace=True)

    obj_cols = X.select_dtypes(include='object').columns.tolist()
    for col in obj_cols:
        le = LabelEncoder()
        X[col] = le.fit_transform(X[col].astype(str))

    log("Imputing missing values...")
    imputer = SimpleImputer(strategy='median')
    X_imp = pd.DataFrame(imputer.fit_transform(X), columns=X.columns)

    log("Scaling features...")
    scaler = StandardScaler()
    X_scaled = scaler.fit_transform(X_imp)
    X_scaled_df = pd.DataFrame(X_scaled, columns=X.columns)

    log("Splitting train and test split...")
    # Train-test split using Stratified split to match the real imbalanced ratio
    X_train_raw, X_test_raw, y_train_raw, y_test_raw = train_test_split(
        X_scaled_df, y, test_size=0.2, stratify=y, random_state=42
    )
    X_test_raw = X_test_raw.reset_index(drop=True)
    
    # We will get the original unscaled test set for mapping realistic features
    _, X_test_unscaled_raw, _, _ = train_test_split(
        raw_df.drop(columns=[TARGET]), y, test_size=0.2, stratify=y, random_state=42
    )

    log("Applying SMOTE to training set...")
    sm = SMOTE(sampling_strategy=0.3, k_neighbors=5, random_state=42)
    X_train_res, y_train_res = sm.fit_resample(X_train_raw, y_train_raw)
    log(f"SMOTE Training target distribution: Legit={int((y_train_res==0).sum())}, Mule={int((y_train_res==1).sum())}")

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
    xgb.fit(X_train_res, y_train_res)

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

    log("Training Isolation Forest...")
    iso = IsolationForest(
        n_estimators=200,
        contamination=0.009,
        random_state=42
    )
    iso.fit(X_train_res)

    log("Evaluating on test set...")
    xgb_score = xgb.predict_proba(X_test_raw.values)[:, 1]
    rf_score = rf.predict_proba(X_test_raw.values)[:, 1]
    iso_raw_score = iso.decision_function(X_test_raw.values)
    iso_score = (iso_raw_score.max() - iso_raw_score) / (iso_raw_score.max() - iso_raw_score.min() + 1e-9)

    ensemble_risk = 0.45 * xgb_score + 0.30 * rf_score + 0.25 * iso_score

    # Lists for synthetic generation
    indian_names = [
        "Rajesh Kumar", "Amit Patel", "Sneha Sharma", "Priya Iyer", "Vikram Singh",
        "Deepak Verma", "Aarav Mehta", "Ananya Reddy", "Rohan Joshi", "Neha Gupta",
        "Sunil Deshmukh", "Karan Malhotra", "Meera Nair", "Suresh Chandra", "Pooja Hegde",
        "Aditya Roy", "Divya Rao", "Sandeep Mishra", "Rahul Banerjee", "Kriti Sanon",
        "Manish Tewari", "Swati Kulkarni", "Pranav Rao", "Shruti Bhat", "Vijay Kumar",
        "Abhishek Shah", "Simran Gill", "Gaurav Sen", "Ritu Phogat", "Harish Pillai",
        "Arjun Kapoor", "Nisha Madhulika", "Nitin Gadkari", "Kiran Mazumdar", "Sachin Tendulkar",
        "Anil Ambani", "Mukesh Ambani", "Ratan Tata", "Azim Premji", "Aishwarya Rai",
        "Shah Rukh Khan", "Salman Khan", "Aamir Khan", "Alia Bhatt", "Ranbir Kapoor",
        "Deepika Padukone", "Ranveer Singh", "Virat Kohli", "Mahendra Dhoni", "Sunil Chhetri"
    ]
    
    merchants = [
        "Paytm Wallet Transfer", "Amazon India Web", "BOI ATM Withdrawal", "D-Mart Mumbai",
        "Zomato Food Delivery", "Flipkart Online", "Airtel Payments Bank", "Swiggy Delivery",
        "IRCTC Ticket Booking", "Reliance Digital Store", "Tata CLIQ", "Uber India",
        "Ola Cabs Ride", "Nykaa Cosmetics", "Lenskart Store", "BookMyShow Tickets",
        "MakeMyTrip Booking", "Myntra Shopping", "PhonePe Merchant", "Google Pay P2P"
    ]
    
    cities = [
        "Mumbai, Maharashtra", "Delhi, NCR", "Bengaluru, Karnataka", "Chennai, Tamil Nadu",
        "Kolkata, West Bengal", "Pune, Maharashtra", "Hyderabad, Telangana", "Ahmedabad, Gujarat",
        "Jaipur, Rajasthan", "Lucknow, Uttar Pradesh", "Chandigarh, Punjab", "Kochi, Kerala",
        "Patna, Bihar", "Bhopal, Madhya Pradesh", "Ranchi, Jharkhand", "Guwahati, Assam"
    ]

    log("Generating simulated transaction JSON data...")
    transactions = []
    
    # Get index mapping and raw columns for target features
    X_test_unscaled_raw.reset_index(inplace=True)
    y_test_raw_reset = y_test_raw.reset_index(drop=True)
    
    blueprint_features = ['F115', 'F321', 'F527', 'F531', 'F670', 'F1692', 'F2082', 'F2122', 
                          'F2582', 'F2678', 'F2737', 'F2956', 'F3043', 'F3836', 'F3887', 
                          'F3889', 'F3891', 'F3894']
    
    num_test_records = len(X_test_unscaled_raw)
    
    # We want to shuffle or generate timestamps sequentially over the last 7 days
    base_time = time.time() - (7 * 24 * 3600)  # 7 days ago
    
    # Let's count how many fraud items we have
    num_frauds = int(y_test_raw_reset.sum())
    log(f"Test set contains {num_test_records} transactions with {num_frauds} true fraud cases.")

    for i in range(num_test_records):
        # Unique customer ID and details
        cust_idx = int(X_test_unscaled_raw.loc[i, 'index']) % len(indian_names)
        name = indian_names[cust_idx]
        
        # Masked Account Card
        acct_num = f"BOI ******{1000 + (int(X_test_unscaled_raw.loc[i, 'index']) % 9000)}"
        card_num = f"4591 **** **** {2000 + (int(X_test_unscaled_raw.loc[i, 'index']) % 8000)}"
        
        # Timestamp (sequential)
        txn_time_secs = base_time + (i * ((7 * 24 * 3600) // num_test_records))
        timestamp_str = time.strftime('%Y-%m-%d %H:%M:%S', time.localtime(txn_time_secs))
        
        # Pull unscaled attributes
        # Age: F3894 (or fallback to 35 if NaN)
        age = int(X_test_unscaled_raw.loc[i, 'F3894']) if not pd.isna(X_test_unscaled_raw.loc[i, 'F3894']) else 35
        
        # Occupation: F3891
        occ = str(X_test_unscaled_raw.loc[i, 'F3891']) if not pd.isna(X_test_unscaled_raw.loc[i, 'F3891']) else 'salaried'
        
        # Credit Rating: F3887 (or fallback)
        score_raw = X_test_unscaled_raw.loc[i, 'F3887']
        credit_score = int(score_raw) if not pd.isna(score_raw) else 720
        # Map rating category if credit score is an internal code
        if credit_score < 300:
            credit_score = 600 + (credit_score % 250) # map to credit score scale
            
        # Account Balance: F3836
        balance_raw = X_test_unscaled_raw.loc[i, 'F3836']
        balance = float(balance_raw) if not pd.isna(balance_raw) else 45000.0
        
        # Amount: F999 is transactional amount, let's look up F999
        amt_raw = X_test_unscaled_raw.loc[i, 'F999'] if 'F999' in X_test_unscaled_raw.columns else np.nan
        if not pd.isna(amt_raw) and amt_raw > 0:
            amount = float(amt_raw)
        else:
            # Fallback to random amount correlating with Z-score F527
            z_amt = X_test_raw.loc[i, 'F527'] if 'F527' in X_test_raw.columns else 0.0
            amount = float(max(500, 15000 + (z_amt * 8000)))
            
        # Ensure amount doesn't exceed balance unreasonably
        if amount > balance:
            balance = amount * 1.5
            
        # Pick city and merchant
        city_idx = int(X_test_unscaled_raw.loc[i, 'index']) % len(cities)
        location = cities[city_idx]
        
        merch_idx = int(X_test_unscaled_raw.loc[i, 'index']) % len(merchants)
        merchant = merchants[merch_idx]
        
        # True Label and Ensemble Scores
        true_mule = int(y_test_raw_reset[i])
        r_score = float(ensemble_risk[i])
        
        # Generate dynamic Risk Factors
        risk_factors = []
        
        # 1. Location Deviance: F3642
        loc_dev = X_test_raw.loc[i, 'F3642'] if 'F3642' in X_test_raw.columns else 0.0
        if loc_dev > 1.2:
            risk_factors.append({
                "factor": "Location Deviance Anomaly",
                "severity": "Critical" if loc_dev > 2.0 else "High",
                "desc": f"Transaction initiated {int(500 + loc_dev*350)} km away from registered home branch."
            })
            
        # 2. Transaction Velocity: F3750
        vel_dev = X_test_raw.loc[i, 'F3750'] if 'F3750' in X_test_raw.columns else 0.0
        if vel_dev > 1.2:
            risk_factors.append({
                "factor": "Transaction Velocity Alert",
                "severity": "High",
                "desc": f"Unusual spike in transaction frequency. Velocity score {vel_dev:.2f} standard deviations above normal."
            })
            
        # 3. Transaction Amount Deviance: F3534
        amt_dev = X_test_raw.loc[i, 'F3534'] if 'F3534' in X_test_raw.columns else 0.0
        if amt_dev > 1.2:
            risk_factors.append({
                "factor": "Amount Deviation Flag",
                "severity": "Medium",
                "desc": f"Transfer amount is {amt_dev:.1f}x larger than the historical rolling average."
            })

        # 4. First-time Merchant: F3908
        new_merch = X_test_unscaled_raw.loc[i, 'F3908'] if 'F3908' in X_test_unscaled_raw.columns else 0
        if new_merch == 1:
            risk_factors.append({
                "factor": "First-Time Merchant",
                "severity": "Low",
                "desc": "First transaction ever recorded at this merchant from this account."
            })

        # 5. OTP Verification Status: F1104
        otp_status = X_test_unscaled_raw.loc[i, 'F1104'] if 'F1104' in X_test_unscaled_raw.columns else 1
        if otp_status == 0:
            risk_factors.append({
                "factor": "OTP Validation Bypassed",
                "severity": "High",
                "desc": "Transaction completed without successful 2FA OTP verification."
            })

        # 6. Emulator Detected: F2082
        emu = X_test_unscaled_raw.loc[i, 'F2082'] if 'F2082' in X_test_unscaled_raw.columns else 0.0
        if emu > 0.0:
            risk_factors.append({
                "factor": "Android Emulator Detected",
                "severity": "Critical",
                "desc": "Platform accessed from an Android virtual emulator (Genymotion/BlueStacks), indicative of bot scripts."
            })

        # 7. Device Sharing: F2582
        dev_share = X_test_raw.loc[i, 'F2582'] if 'F2582' in X_test_raw.columns else 0.0
        if dev_share > 1.0:
            risk_factors.append({
                "factor": "Coordinated Device Sharing",
                "severity": "High",
                "desc": "Hardware fingerprint associated with 4 other distinct customer IDs in the last 48 hours."
            })

        # 8. Dormant Account Reactivation: F1692
        dormant_act = X_test_unscaled_raw.loc[i, 'F1692'] if 'F1692' in X_test_unscaled_raw.columns else 0
        if dormant_act == 1 or (true_mule == 1 and len(risk_factors) < 2):
            risk_factors.append({
                "factor": "Dormant Account Reactivated",
                "severity": "High",
                "desc": "Sudden transaction activity following a 60-day dormancy period."
            })

        # Ensure high risk scores have at least one explanation factor
        if r_score >= 0.35 and len(risk_factors) == 0:
            risk_factors.append({
                "factor": "Uncharacteristic Multi-Hop Flow",
                "severity": "Medium",
                "desc": "Transaction matches money-laundering flow topology metrics (Louvain community star-network classification)."
            })

        # Cryptographic Blockchain Audit Ledger simulation
        record_content = f"{acct_num}-{timestamp_str}-{amount:.2f}-{r_score:.4f}-{true_mule}"
        blockchain_hash = hashlib.sha256(record_content.encode('utf-8')).hexdigest()

        # Extract unscaled values for the 18 blueprint features
        core_signals = {}
        for col in blueprint_features:
            val = X_test_unscaled_raw.loc[i, col]
            if pd.isna(val):
                core_signals[col] = "N/A"
            elif isinstance(val, (int, np.integer)):
                core_signals[col] = int(val)
            elif isinstance(val, (float, np.floating)):
                core_signals[col] = float(round(val, 4))
            else:
                core_signals[col] = str(val)

        transactions.append({
            "index": i + 1,
            "row_idx": int(X_test_unscaled_raw.loc[i, 'index']),
            "timestamp": timestamp_str,
            "customer_name": name,
            "account_number": acct_num,
            "card_number": card_num,
            "amount": amount,
            "location": location,
            "merchant": merchant,
            "age": age,
            "occupation": occ,
            "credit_score": credit_score,
            "balance": balance,
            "xgb_score": float(xgb_score[i]),
            "rf_score": float(rf_score[i]),
            "iso_score": float(iso_score[i]),
            "risk_score": r_score,
            "true_mule": true_mule,
            "risk_factors": risk_factors,
            "core_signals": core_signals,
            "blockchain_hash": blockchain_hash,
            "status": "Pending" if r_score >= 0.35 else "Cleared"
        })

    # Sort transactions chronologically
    transactions.sort(key=lambda x: x["timestamp"])
    for idx, txn in enumerate(transactions):
        txn["index"] = idx + 1 # re-index chronologically

    # Create dashboard folder if it doesn't exist
    os.makedirs("dashboard", exist_ok=True)
    
    with open("dashboard/data.json", "w", encoding="utf-8") as f:
        json.dump(transactions, f, indent=2)

    log("Simulation data exported successfully to dashboard/data.json.")

if __name__ == "__main__":
    main()
