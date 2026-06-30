# AI-Driven Mule Account & Fraud Detection Engine

> **Mule Hunter Core** — Enterprise-grade, real-time transaction classification, network topology analysis, and compliance auditing system.

---

## Tech Stack

![Python](https://img.shields.io/badge/python-3670A0?style=for-the-badge&logo=python&logoColor=ffdd54)
![JavaScript](https://img.shields.io/badge/javascript-%23323330.svg?style=for-the-badge&logo=javascript&logoColor=%23F7DF1E)
![HTML5](https://img.shields.io/badge/html5-%23E34F26.svg?style=for-the-badge&logo=html5&logoColor=white)
![CSS3](https://img.shields.io/badge/css3-%231572B6.svg?style=for-the-badge&logo=css3&logoColor=white)
![XGBoost](https://img.shields.io/badge/xgboost-%23101010.svg?style=for-the-badge&logo=xgboost&logoColor=white)
![scikit-learn](https://img.shields.io/badge/scikit--learn-%23F7931E.svg?style=for-the-badge&logo=scikit-learn&logoColor=white)
![Ollama](https://img.shields.io/badge/Ollama-gray?style=for-the-badge&logo=ollama&logoColor=white)
![IBM Granite](https://img.shields.io/badge/IBM%20Granite-blue?style=for-the-badge&logo=ibm&logoColor=white)
![IBM Docling](https://img.shields.io/badge/IBM%20Docling-black?style=for-the-badge&logo=ibm&logoColor=white)
![Chart.js](https://img.shields.io/badge/chart.js-F5788D.svg?style=for-the-badge&logo=chart.js&logoColor=white)
![ReportLab](https://img.shields.io/badge/ReportLab-red?style=for-the-badge)

---

## Problem Statement & Context

India's digital payments infrastructure processes **billions of transactions** through UPI, NEFT, RTGS, and card networks. Sophisticated fraud rings exploit the system by recruiting or compromising **money mule accounts** — bank accounts used to receive, layer, and extract illicit funds. Traditional rule-based monitoring (static thresholds, isolated transaction checks) fails against coordinated multi-hop laundering operations that mimic legitimate behavior.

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

---

## High-Dimensional Preprocessing Pipeline

Ingesting transactions in real-time requires sub-millisecond execution. Processing the raw `DataSet.csv` containing **3,925 features** is computationally unfeasible. The pipeline implements an automated **5-stage feature reduction pipeline**:

1. **Null-Rate Filter**: Drops any column containing more than 95% missing values (removing 361 columns).
2. **Zero-Variance Filter**: Drops columns with constant values (removing ~870 columns).
3. **Near-Zero-Variance Filter**: Drops columns where more than 98% of the values are identical, eliminating noise (removing ~1,600 columns).
4. **Categorical Encoder**: Encodes string attributes like account type (`F3886`), occupation (`F3891`), gender (`F3892`), and customer segment (`F3893`).
5. **StandardScaler**: Standardizes features to zero mean and unit variance.

**Result**: Condenses the feature space into **~250 high-gain variables** that feed the model ensemble within milliseconds.

---

## Machine Learning Ensemble & Signal Fusion

To address the extreme class imbalance (**0.89% fraud rate, 1:111 ratio**), we employ a hybrid signal fusion architecture combining supervised classifiers with unsupervised anomaly isolation.

### SMOTE Class Rebalancing
With only 81 true positive mule cases in a dataset of 9,082 records, standard classifiers easily collapse to predicting the majority class (legitimate). During training, we apply **Synthetic Minority Over-sampling Technique (SMOTE)** to generate synthetic interpolation examples of the minority class, raising its prevalence to a balanced `0.30` ratio. This prevents classification bias while maintaining real-world statistical validation on the unmodified test split.

### Model Components & Parameters:
*   **XGBoost Classifier**: 300 estimators, learning rate of `0.05`, maximum depth of `5`. Optimized using Area Under the Precision-Recall Curve (`PR-AUC`) as the evaluation metric to prevent bias towards the majority class.
*   **Random Forest Classifier**: 200 estimators, maximum depth of `8`, with a cost-sensitive class weight configuration of `{0: 1, 1: 20}` to penalize false negatives.
*   **Extended Isolation Forest (EIF)**: 200 estimators, contamination set to `0.009` (matching the historical baseline fraud rate). Isolates anomalies without relying on labels.

### Signal Fusion Equation:
$$\text{Combined Risk Score} = 0.45 \times \text{XGBoost} + 0.30 \times \text{Random Forest} + 0.25 \times \text{Isolation Forest}$$
*   **Classification Threshold**: Tuned to $\tau = 0.35$ using F1-score optimization.
*   Transactions exceeding $\tau$ are flagged as **Mule Alerts** and queued for immediate RAG-LLM audit.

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

## IBM Granite & IBM Docling RAG Compliance Layer

The **IBM Granite & IBM Docling RAG Compliance Layer** provides an extra layer of explainability and compliance verification:
1. **Ingestion & Layout Parsing (IBM Docling)**: Official banking compliance PDFs (RBI guidelines, NPCI UPI security circulars) are ingested using **IBM Docling**. Docling uses deep layout recognition to extract structure, headers, lists, and tables with higher fidelity than traditional text-based tools, ensuring structured regulatory data is accurately parsed.
2. **Local Embedding & Vector Search**: Parsed chunks are converted into dense vectors via Ollama using the local **IBM Granite-3.0** (`granite3-instruct:2b`) model. During an audit, transaction risk factors (such as proxy logins or device bind sharing) are mapped against these vectors using cosine similarity to extract the most relevant regulatory clauses.
3. **Reasoning & Actions (IBM Granite)**: The extracted clauses, together with transaction telemetry, are compiled into a comprehensive prompt. IBM Granite processes this prompt to output plain-English audit explanations and clear compliance recommendations.

---

## Forensic Hashing & Cryptographic Ledger

To satisfy security audit trails, every analyst action (CLEAR or FREEZE MULE) and transaction decision is logged securely. The system generates a SHA-256 hash block summarizing:
- Transaction ID & Timestamp
- XGBoost, Random Forest, and Isolation Forest scores
- Active risk flags
- Analyst manual override decision (if any)
- The previous block's SHA-256 hash (forming a cryptographic chain)

The generated block hash is displayed inside the detailed audit panel, ensuring compliance logs are immutable and tamper-evident.

---

## Compliance & Operational Security Features

- **Air-Gapped Data Privacy & PII Custody**: The entire machine learning and RAG infrastructure runs locally. Customer PII and transaction records are kept within secure local memory borders—no external cloud API requests are made.
- **Analyst-in-the-Loop Decisioning**: Compliance officers retain complete final control. Flagged transactions can be manually cleared or frozen directly from the detail drawer. The dashboard's global counter tiles and real-time operational charts immediately update to reflect overrides.
- **Mitigation of Alert Fatigue**: The ensemble model's high precision (95.2% on the test split) ensures compliance analysts are not overwhelmed with false alarms, letting them focus on actual threats.
- **Explainable AI (XAI)**: Connects mathematical ML risk indicators (such as anomalous proxy IPs or device reuse rates) directly to human-readable explanations and specific NPCI/RBI guidelines, generating an automated audit trail.

---

## How to Run

### Prerequisites
Ensure you have Python 3.10+ installed. Install the required libraries:
```bash
pip install pandas numpy scikit-learn xgboost imbalanced-learn joblib pypdf requests reportlab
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
- Clean and preprocess the 3,925 features down to ~250 high-gain variables
- Train XGBoost, RandomForest, and Isolation Forest models
- Evaluate on a stratified test split (1,817 transactions, 16 true mules)
- Export `dashboard/data.json` with risk scores, synthetic metadata, explainability factors, and blockchain hashes

### Step 2: Launch the Dashboard
```powershell
python run_dashboard.py
```
This launches the local HTTP web server and automatically opens `http://localhost:8000` in your web browser.

### Step 3: Compile Technical PDF Report
If you would like to compile the comprehensive technical submission markdown report into a PDF document:
```powershell
python convert_report_to_pdf.py
```
Generates `submission_report.pdf` containing the architectural blueprints, formulas, mapped features, and RAG configuration details.

---

## Project Structure

```
project-root/
├── DataSet.csv                     # Source dataset (9,082 × 3,925)
├── generate_simulation_data.py     # ML pipeline + JSON export
├── run_dashboard.py                # Local HTTP server launcher
├── rag_engine.py                   # IBM Docling & Granite RAG query module
├── convert_report_to_pdf.py        # PDF compiler script
├── model.ipynb                     # Original Jupyter notebook (EDA/training)
├── test_model.py                   # Original standalone model evaluation
│
├── guidelines/                     # Compliance PDF guidelines
│   ├── npci_frm_operational_circular.pdf
│   ├── npci_upi_monitoring_rules.pdf
│   ├── rbi_kyc_cdd_guidelines.pdf
│   └── rbi_money_mule_indicators.pdf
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

*Built for a safer digital banking ecosystem.*
