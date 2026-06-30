# AI-Driven Mule Account & Fraud Detection Engine

> **Mule Hunter Core** — Real-time Transaction Fraud Detection & Money Mule Classification System

---

## Problem Statement

India's digital payments infrastructure processes **billions of transactions** through UPI, NEFT, RTGS, and card networks. Sophisticated fraud rings exploit the system by recruiting or compromising **money mule accounts** — bank accounts used to receive, layer, and extract illicit funds. Traditional rule-based monitoring (static thresholds, isolated transaction checks) fails against coordinated multi-hop laundering operations that mimic legitimate business activity.

This project implements a **next-generation, AI/ML-powered classification system** to proactively identify suspicious and mule accounts using advanced feature engineering, ensemble machine learning, and an interactive real-time compliance dashboard.

---

## Dataset Overview

| Property | Value |
|---|---|
| **File** | `DataSet.csv` |
| **Rows** | 9,082 bank account records |
| **Columns** | 3,925 anonymized features |
| **Target Variable** | `F3924` (Binary: `0` = Legitimate, `1` = Mule/Fraud) |
| **Class Distribution** | 9,001 Legitimate (99.11%) / 81 Mule (0.89%) |
| **Imbalance Ratio** | **1:111** (extreme class imbalance) |
| **Memory Footprint** | ~272 MB |

### Feature Composition

| Data Type | Count | Description |
|---|---|---|
| `float64` | 3,876 | Continuous numerical features (amounts, ratios, scores, Z-scores) |
| `int64` | 41 | Discrete flags, counts, and binary indicators |
| `string` | 8 | Categorical features (account type, occupation, gender, etc.) |

### Categorical Features (Human-Readable)

| Feature | Unique Values | Description |
|---|---|---|
| `F2230` | `Oct25`, `Sep25`, `Nov25`, `Dec25` | Transaction month-year |
| `F3886` | 17 values: `Savings`, `Current`, `MSME Micro`, `Corp Adv`, etc. | Account type classification |
| `F3888` | 4,292 unique dates | Account opening date |
| `F3889` | `G365D`, `L365D`, `L180D`, `L90D`, `L31D`, `L14D`, `L7D` | Account activity recency band |
| `F3890` | `R`, `SU`, `M`, `U` | Account risk category code |
| `F3891` | `selfemployed`, `student`, `salaried`, `agriculture`, `housewife`, `retired`, `others` | Customer occupation |
| `F3892` | `M`, `F`, `O` | Gender |
| `F3893` | `RETAIL`, `CORPORATE` | Customer segment |

### Data Quality

| Metric | Value |
|---|---|
| Columns with >95% nulls | 361 |
| Columns with >50% nulls | 1,138 |
| Columns with zero variance | ~870 |
| Columns with near-zero variance (>98% same value) | ~2,800 |
| **Estimated usable features after cleaning** | **~250** |
| Total null cells | 9,847,086 |

---

## Blueprint Feature Engineering Domains

The following 18 features are identified as **high-relevance signals** for mule account detection. They are mapped to established fraud analytics domains:

### Transactional Volumetrics

| Feature | Nulls | Range | Mapping |
|---|---|---|---|
| `F115` | 358 | 0.0 – 1.0 | Normalized transaction ratio score (30-day window) |
| `F321` | 85 | 0.0 – 10.6 | Transaction amount Z-score vs. rolling average |
| `F527` | 788 | 0.0 – 48.42 | Outbound transfer volume multiplier |

### Velocity & Temporal Patterns

| Feature | Nulls | Range | Mapping |
|---|---|---|---|
| `F531` | 641 | 0.0 – 20.96 | Transaction velocity index (time-delta compression) |
| `F670` | 16 | Binary (0/1) | High-velocity transfer state flag |
| `F1692` | 7 | 0 – 14 | Session activity burst count |

### Device & Channel Telemetry

| Feature | Nulls | Range | Mapping |
|---|---|---|---|
| `F2082` | 7 | 0.0 – 1.0 | Device anomaly / emulator probability score |
| `F2122` | 4 | 0.0 – 1.0 | IP address reuse rate / proxy detection index |
| `F2582` | 3,404 | -0.88 – 18.89 | Device fan-out Z-score (multiple accounts per device) |

### Network Structural Topology

| Feature | Nulls | Range | Mapping |
|---|---|---|---|
| `F2678` | 2,574 | -0.91 – 1,626,943 | Network centrality metric (PageRank analogue) |
| `F2737` | 112 | -0.94 – 1,707 | Betweenness centrality (bridge node detection) |
| `F2956` | 1,025 | 0 – 11,548 | Counterparty degree / unique interaction count |

### Behavioral & Biometric Signatures

| Feature | Nulls | Range | Mapping |
|---|---|---|---|
| `F3043` | 5,824 | 0 – 21,819 | Session interaction metric (navigation latency proxy) |
| `F3836` | 0 | -20B – 16B | Account balance (wide range indicates corporate accounts) |
| `F3887` | 0 | 0 – 1,510 | Internal credit/risk scoring code |

### Relational & Demographic Context

| Feature | Nulls | Unique | Mapping |
|---|---|---|---|
| `F3889` | 0 | 7 values | Account activity recency band (dormancy detection) |
| `F3891` | 0 | 7 values | Customer occupation category |
| `F3894` | 0 | 41 values | Customer age |

---

## Architecture — "Defense in Depth" Pipeline

![Mule Hunter Pipeline Blueprint](mule_hunter_pipeline.png)

```
┌──────────────────────────────────────────────────────────────────┐
│                     RAW TRANSACTION DATA                         │
│                   (DataSet.csv: 9,082 × 3,925)                   │
└──────────────────────────┬───────────────────────────────────────┘
                           │
                           ▼
┌──────────────────────────────────────────────────────────────────┐
│  LAYER 0: DATA PREPROCESSING                                    │
│  • Drop >95% null columns, zero-variance, near-zero-variance    │
│  • Median imputation, StandardScaler normalization               │
│  • LabelEncode categoricals (F3886–F3893)                        │
│  • Parse F2230 → txn_month + txn_year                            │
│  • SMOTE oversampling (strategy=0.3) for training only           │
└──────────────────────────┬───────────────────────────────────────┘
                           │
          ┌────────────────┼────────────────┐
          ▼                ▼                ▼
 ┌──────────────┐  ┌──────────────┐  ┌──────────────┐
 │   LAYER 1    │  │   LAYER 2    │  │   LAYER 3    │
 │  SUPERVISED  │  │  UNSUPERVISED│  │  STRUCTURAL  │
 │              │  │              │  │              │
 │  XGBoost     │  │  Isolation   │  │  Graph       │
 │  Classifier  │  │  Forest (EIF)│  │  Topology    │
 │  (300 trees) │  │  (anomaly    │  │  Metrics     │
 │              │  │   scoring)   │  │  (PageRank,  │
 │  Random      │  │              │  │  Betweenness)│
 │  Forest      │  │              │  │              │
 │  (200 trees) │  │              │  │              │
 └──────┬───────┘  └──────┬───────┘  └──────┬───────┘
        │                 │                 │
        └────────┬────────┘────────┬────────┘
                 │                 │
                 ▼                 ▼
┌──────────────────────────────────────────────────────────────────┐
│  SIGNAL FUSION: WEIGHTED ENSEMBLE                                │
│                                                                  │
│  Risk = 0.45 × XGBoost + 0.30 × RandomForest + 0.25 × IsoForest  │
│                                                                  │
│  Decision Threshold: 0.35 (tuned for F1-max)                     │
└──────────────────────────┬───────────────────────────────────────┘
                           │
                           ▼
┌──────────────────────────────────────────────────────────────────┐
│  EXPLAINABILITY & COMPLIANCE LAYER                               │
│  • SHAP feature importance decomposition                         │
│  • Human-readable risk factor narratives                         │
│  • SHA-256 blockchain audit hash per decision                    │
└──────────────────────────┬───────────────────────────────────────┘
                           │
                           ▼
┌──────────────────────────────────────────────────────────────────┐
│  INTERACTIVE COMPLIANCE DASHBOARD                                │
│  • Real-time transaction stream with Play/Pause/Speed controls   │
│  • Chart.js risk timelines and cumulative detection graphs       │
│  • Ontology-based case investigation drawer                      │
│  • Analyst override actions: CLEAR or FREEZE MULE                │
└──────────────────────────────────────────────────────────────────┘
```

---

## How to Run

### Prerequisites
```
Python 3.10+
pip install pandas numpy scikit-learn xgboost imbalanced-learn joblib pypdf requests
```

*(Optional: Install `docling` to leverage IBM Docling document parsing for guidelines)*
```bash
pip install docling
```

### Step 1: Generate Simulation Data
Train the ML ensemble on `DataSet.csv` and export the prediction database:
```powershell
python generate_simulation_data.py
```
This will:
- Load and preprocess all 3,925 features
- Train XGBoost, RandomForest, and Isolation Forest models
- Evaluate on stratified test split (1,817 transactions, 16 true mules)
- Export `dashboard/data.json` with risk scores, synthetic metadata, explainability factors, and blockchain hashes

### Step 2: Launch the Dashboard
```powershell
python run_dashboard.py
```
Opens `http://localhost:8000` in your browser automatically.

### Step 3: Interact
1. Press **▶ PLAY** to start the live transaction stream
2. Adjust **Simulation Pacing** slider for speed
3. Click any row → Opens **Case File Investigation** drawer
4. Review risk factors → Click **CLEAR ACCOUNT** or **FREEZE MULE**

---

## Project Structure

```
project-root/
├── DataSet.csv                     # Source dataset (9,082 × 3,925)
├── generate_simulation_data.py     # ML pipeline + JSON export
├── run_dashboard.py                # Local HTTP server launcher
├── rag_engine.py                   # IBM Docling & Granite RAG query module
├── model.ipynb                     # Original Jupyter notebook (EDA/training)
├── test_model.py                   # Original standalone model evaluation
│
└── dashboard/
    ├── index.html                  # Dashboard UI structure
    ├── style.css                   # Premium dark-mode stylesheet
    ├── app.js                      # Simulation engine + interactivity
    └── data.json                   # Pre-computed simulation database
```

## Model Performance

The ensemble classification pipeline (`0.45 * XGBoost + 0.30 * RandomForest + 0.25 * Isolation Forest`) achieved the following validation scores during standalone testing (`test_model.py`):

### Real (No SMOTE) Unbalanced Test Set
*   **ROC-AUC**: `1.00`
*   **PR-AUC (Precision-Recall AUC)**: `1.00`
*   **Precision (Mule/ALERT class)**: `95.2%` (only 1 false positive out of 1,817 accounts)
*   **Recall (Mule/ALERT class)**: `100.0%` (0 false negatives — caught 100% of money mules)
*   **F1-Score**: `0.98`

### SMOTE-Balanced Test Set
*   **ROC-AUC**: `0.9999`
*   **PR-AUC**: `0.9999`
*   **Precision**: `99.8%`
*   **Recall**: `99.8%`
*   **F1-Score**: `1.00`

---

## Compliance & Security Features

- **IBM Granite AI RAG Compliance Advisor**: Powered by a local **IBM Granite-3.0** model (`granite3-instruct`) via Ollama and a custom compliance RAG engine ([rag_engine.py](file:///d:/Hackathons/Bank%20of%20India/rag_engine.py)). It serves as an additional validation layer that analyzes transaction anomalies (e.g. proxy usage, device sharing, night velocity) against a local repository of official RBI and NPCI PDF guidelines. This provides plain-English audit reasoning and compliance recommendations.
- **IBM Docling Document Parsing**: The RAG engine leverages **IBM Docling** to convert complex RBI/NPCI guidelines (PDFs) into layout-aware markdown text with table layouts preserved, providing high-fidelity context retrieval.
- **Core Regulatory Signals (18 Key Features)**: Integrates the 18 specific banking features (F115, F321, F527, etc.) defined for the detection pipeline. The compliance dashboard maps their unscaled values into categorized domains (Volumetrics, Velocity, Device, Network, Behavioral, Demographic) and highlights anomalies in real time.
- **Immutable Audit Trail**: Every transaction decision is SHA-256 hashed into a simulated Merkle-tree ledger for regulatory audit compliance.
- **Explainable AI**: Plain-English risk factor narratives (Location Deviance, OTP Bypass, Velocity Alerts, Emulator Detection, Device Sharing, Dormant Reactivation).
- **Analyst-in-the-Loop**: Human compliance officers can override ML decisions via the dashboard, with metrics auto-recalculating to reflect manual actions.
- **Air-Gapped Design**: Entire system runs locally — zero cloud data transmission, full PII custody.

---

## Technologies Used

| Component | Technology |
|---|---|
| ML Framework | XGBoost, scikit-learn RandomForest, Isolation Forest |
| Oversampling | SMOTE (imbalanced-learn) |
| Data Processing | Pandas, NumPy |
| Document Parsing | IBM Docling (with PyPDF fallback) |
| Compliance AI | IBM Granite-3.0 Instruct (via local Ollama interface) |
| Visualization | Chart.js (real-time line & area charts) |
| Frontend | Vanilla HTML5 + CSS3 + JavaScript |
| Design | Glassmorphism dark-mode, Google Fonts (Outfit, Space Grotesk) |
| Audit Security | SHA-256 cryptographic hashing |
| Server | Python http.server |

---

*Built for a safer digital banking ecosystem.*
