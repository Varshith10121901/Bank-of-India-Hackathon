import os
import sys
import subprocess

# Ensure reportlab is installed
try:
    import reportlab
except ImportError:
    print("[+] reportlab not found. Installing via pip...")
    subprocess.run([sys.executable, "-m", "pip", "install", "reportlab"], check=True)

from reportlab.lib.pagesizes import letter
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib import colors

os.makedirs("guidelines", exist_ok=True)

def build_pdf(filename, title, content_paragraphs):
    filepath = os.path.join("guidelines", filename)
    doc = SimpleDocTemplate(filepath, pagesize=letter,
                            rightMargin=54, leftMargin=54,
                            topMargin=54, bottomMargin=54)
    styles = getSampleStyleSheet()
    
    # Custom Styles
    title_style = ParagraphStyle(
        'DocTitle',
        parent=styles['Heading1'],
        fontName='Helvetica-Bold',
        fontSize=18,
        leading=22,
        textColor=colors.HexColor('#0054a6'),
        spaceAfter=15
    )
    
    section_style = ParagraphStyle(
        'DocSection',
        parent=styles['Heading2'],
        fontName='Helvetica-Bold',
        fontSize=12,
        leading=16,
        textColor=colors.HexColor('#ff7300'),
        spaceBefore=10,
        spaceAfter=5
    )
    
    body_style = ParagraphStyle(
        'DocBody',
        parent=styles['Normal'],
        fontName='Helvetica',
        fontSize=10,
        leading=14,
        spaceAfter=8
    )

    story = []
    story.append(Paragraph(title, title_style))
    story.append(Spacer(1, 10))
    
    for item in content_paragraphs:
        if item.startswith("SECTION:") or item.startswith("CLAUSE:") or item.startswith("PART:"):
            story.append(Paragraph(item, section_style))
        else:
            story.append(Paragraph(item, body_style))
            
    doc.build(story)
    print(f"[+] Compiled PDF: {filepath}")

# 1. RBI KYC/CDD Guidelines
rbi_kyc_paragraphs = [
    "RESERVE BANK OF INDIA — MASTER DIRECTION ON KNOW YOUR CUSTOMER (KYC)",
    "Document Ref: RBI/DBR/2016-17/39 (Updated June 2026)",
    "PART I: CUSTOMER DUE DILIGENCE (CDD) MANDATES",
    "Section 12: Regulated Entities (REs) must perform thorough Customer Due Diligence at the time of account opening. This includes verifying the identity, age, occupation, and financial standing of the account holder to establish a clear profile.",
    "Section 13: Enhanced Due Diligence (EDD)",
    "REs shall apply Enhanced Due Diligence measures to high-risk customers, including politically exposed persons, non-residents, and account holders with activity profiles inconsistent with their registered details.",
    "Section 14: Occupation Profile Deviance",
    "If an account registered under low-income categories (such as student, housewife, retired, or agricultural laborer) exhibits high-volume or commercial transaction activity (e.g. credit velocity spikes, frequent UPI collections), the system must flag the account for immediate review. REs must verify the source of funds and update occupation credentials within 30 days, or freeze the account pending audit.",
    "PART II: ONGOING MONITORING",
    "Section 22: Transactions must be monitored in relation to the customer's risk profile, source of funds, and occupation. Unusual transaction patterns, such as sudden multi-lakh deposits followed by immediate transfers, constitute grounds for Suspicious Transaction Report (STR) filing."
]

# 2. NPCI UPI Monitoring Rules
npci_upi_paragraphs = [
    "NATIONAL PAYMENTS CORPORATION OF INDIA (NPCI) — UPI FRM RULES",
    "Document Ref: NPCI/UPI/FRM-DIR/2025/112",
    "PART I: DEVICE BINDING & TELEMETRY",
    "Clause 4.1: Device-to-Account Binding",
    "All Unified Payments Interface (UPI) transactions must be initiated from a verified device linked to the customer's registered mobile number (MSISDN). Virtual device emulation, OTP bypass attempts, or running the UPI application inside a mobile emulator constitutes high-security alerts.",
    "Clause 4.2: Coordinated Device Sharing",
    "Where a single device hardware identifier (UUID/IMEI) is linked to more than 2 distinct bank accounts owned by different individuals, it shall be flagged as a Coordinated Device Sharing anomaly. Multiple mule accounts are commonly managed from a single device by fraud syndicates.",
    "PART II: VELOCITY LIMITS & TEMPORAL PATTERNS",
    "Clause 5.1: Transaction Velocity Thresholds",
    "Under NPCI Fraud Risk Management (FRM) guidelines, sudden spikes in peer-to-peer (P2P) transfers (e.g., exceeding 15 transactions in 1 hour) or high-frequency transactions initiated during anomalous hours (nighttime 11:00 PM to 5:00 AM) must trigger temporary cool-off periods or step-up authentication."
]

# 3. RBI Money Mule Indicators
rbi_mule_paragraphs = [
    "RESERVE BANK OF INDIA — ADVISORY ON DETECTION AND PREVENTION OF MONEY MULE ACCOUNTS",
    "Document Ref: RBI/CEPD/2026/044",
    "PART I: MONEY MULE MODUS OPERANDI",
    "Clause 2.1: Money mule accounts are third-party accounts used to receive, layer, and launder illicit funds (e.g., from phishing, investment scams, or job fraud). Mule accounts are characterized by a sudden change in transaction volume.",
    "Clause 2.2: Dormancy Reactivation Flag",
    "Accounts that have been dormant for over 180 days (Account Recency and inactivity) and are suddenly reactivated with high-value incoming credits must be flagged as high-risk. These are typically purchased or compromised accounts.",
    "PART II: BEHAVIORAL AND NETWORK ANOMALIES",
    "Clause 3.1: Immediate Outward Layering",
    "Mule accounts rarely hold balances. Credit entries (deposits) are immediately followed by equivalent debit entries (transfers, cash withdrawals) within minutes of receipt, leaving a negligible final balance. This pattern minimizes the risk of funds being frozen by compliance teams.",
    "Clause 3.2: High Counterparty Degree (Network Topology)",
    "Accounts displaying a high network degree (interacting with dozens of unique counterparties in short periods) without a commercial or business license are flagged as potential layer accounts in mule networks."
]

# 4. NPCI FRM Operational Circular
npci_frm_paragraphs = [
    "NPCI OPERATIONAL CIRCULAR — FRAUD RISK MANAGEMENT SYSTEM STANDARDS",
    "Document Ref: NPCI/OC/2025/089",
    "SECTION: REAL-TIME FRAUD DETECTION",
    "Clause 7.1: Regulated entities must deploy automated real-time transaction screening systems utilizing advanced analytics (including XGBoost, GNN, or Isolation Forest).",
    "Clause 7.2: IP and Location Deviance",
    "Transactions originating from IP addresses flagged as VPNs, open proxies, or showing physical distance deviance (e.g. transaction location mismatched with normal mobile device GPS location) must be blocked or held for step-up verification.",
    "SECTION: REPORTING & REGULATORY COMPLIANCE",
    "Clause 8.1: Filing Suspicious Transaction Reports (STR)",
    "Upon confirming a money mule account (e.g. freezing the account due to coordinated device sharing or layering), banks must file an STR with the Financial Intelligence Unit (FIU-IND) within 7 days. Cryptographic ledger logs of transaction records must be preserved as immutable evidence under PMLA Sec 12."
]

# Compile the PDFs
build_pdf("rbi_kyc_cdd_guidelines.pdf", "RBI मास्टर निर्देश — नो योर कस्टमर (KYC) दिशानिर्देश", rbi_kyc_paragraphs)
build_pdf("npci_upi_monitoring_rules.pdf", "NPCI UPI रियल-टाइम मॉनिटरिंग और सुरक्षा दिशानिर्देश", npci_upi_paragraphs)
build_pdf("rbi_money_mule_indicators.pdf", "RBI एडवाइजरी — मनी म्यूल खातों की पहचान और रोकथाम", rbi_mule_paragraphs)
build_pdf("npci_frm_operational_circular.pdf", "NPCI परिपत्र — फ्रॉड रिस्क मैनेजमेंट (FRM) ऑपरेशन्स", npci_frm_paragraphs)

print("[+] All PDF compliance documents generated successfully in 'guidelines/'.")
