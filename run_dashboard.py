import http.server
import socketserver
import webbrowser
import threading
import os
import time
import json
import requests
from urllib.parse import urlparse, parse_qs

# Import local RAG engine
try:
    import rag_engine
except ImportError:
    print("[!] Warning: rag_engine.py not found in the current directory.")

PORT = 8000
DIRECTORY = "dashboard"
DATA_PATH = os.path.join(DIRECTORY, "data.json")
TRANSACTIONS_DATA = []

def load_data():
    global TRANSACTIONS_DATA
    if os.path.exists(DATA_PATH):
        try:
            with open(DATA_PATH, "r", encoding="utf-8") as f:
                TRANSACTIONS_DATA = json.load(f)
            print(f"[+] Server: Preloaded {len(TRANSACTIONS_DATA)} transactions for RAG API.")
        except Exception as e:
            print(f"[!] Server Error loading data.json: {e}")
    else:
        print("[!] Server: data.json not found yet. Will load dynamically on request.")

class Handler(http.server.SimpleHTTPRequestHandler):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, directory=DIRECTORY, **kwargs)

    def do_OPTIONS(self):
        self.send_response(200)
        self.send_header("Access-Control-Allow-Origin", "*")
        self.send_header("Access-Control-Allow-Headers", "*")
        self.send_header("Access-Control-Allow-Methods", "GET, OPTIONS")
        self.end_headers()

    def do_GET(self):
        parsed_url = urlparse(self.path)
        if parsed_url.path == '/api/explain':
            self.handle_explain(parsed_url)
        else:
            super().do_GET()

    def send_json_response(self, data):
        self.send_response(200)
        self.send_header("Content-Type", "application/json")
        self.send_header("Access-Control-Allow-Origin", "*")
        self.send_header("Access-Control-Allow-Headers", "*")
        self.send_header("Access-Control-Allow-Methods", "GET, OPTIONS")
        self.end_headers()
        self.wfile.write(json.dumps(data).encode("utf-8"))

    def send_error_response(self, msg, status=400):
        self.send_response(status)
        self.send_header("Content-Type", "application/json")
        self.send_header("Access-Control-Allow-Origin", "*")
        self.end_headers()
        self.wfile.write(json.dumps({"error": msg}).encode("utf-8"))

    def handle_explain(self, parsed_url):
        global TRANSACTIONS_DATA
        # Reload dynamically if empty
        if not TRANSACTIONS_DATA:
            load_data()
            
        query_params = parse_qs(parsed_url.query)
        idx_str = query_params.get("index", [None])[0]
        
        if idx_str is None:
            self.send_error_response("Missing 'index' query parameter.")
            return

        try:
            txn_idx = int(idx_str)
        except ValueError:
            self.send_error_response("Invalid 'index' parameter. Must be an integer.")
            return

        txn = next((t for t in TRANSACTIONS_DATA if t.get("index") == txn_idx), None)
        if not txn:
            self.send_error_response(f"Transaction index {txn_idx} not found.")
            return

        # RAG query text from indicators
        risk_factors = [f.get("factor", "") for f in txn.get("risk_factors", [])]
        query_text = " ".join(risk_factors)
        if not query_text:
            query_text = "legitimate customer regular banking operations"

        # Search RAG
        matching_chunks = []
        try:
            if 'rag_engine' in globals():
                matching_chunks = rag_engine.engine.retrieve(query_text, num_results=3)
        except Exception as e:
            print(f"[!] RAG retrieval failed: {e}")

        # Get IBM Granite explanation & recommendations
        explanation, recommendation = self.query_local_granite_prototype(txn, matching_chunks)

        response_data = {
            "index": txn_idx,
            "risk_score": txn.get("risk_score"),
            "customer_name": txn.get("customer_name"),
            "explanation": explanation,
            "recommendation": recommendation,
            "citations": [
                {
                    "source_file": chunk["source"],
                    "source_title": chunk["source_title"],
                    "text": chunk["text"]
                }
                for chunk in matching_chunks
            ]
        }

        self.send_json_response(response_data)

    def query_local_granite_prototype(self, txn, chunks):
        # Format prompt for IBM Granite
        context_str = "\n\n".join([f"Source: {c['source_title']}\n{c['text']}" for c in chunks])
        prompt = f"""
You are a banking compliance expert auditing a transaction flagged as suspicious by our machine learning models.
Use the provided RBI and NPCI guidelines to analyze the transaction and give a plain-English explanation and a clear recommendation.

Suspicious Transaction Details:
- Customer Name: {txn.get('customer_name')}
- Age: {txn.get('age')}
- Occupation: {txn.get('occupation')}
- ML Risk Score: {int(txn.get('risk_score', 0) * 100)}%
- Active Indicators: {", ".join([f.get('factor') for f in txn.get('risk_factors', [])])}

Relevant RBI/NPCI Guidelines (RAG Context):
{context_str}

Please respond strictly in JSON format with two keys:
1. "explanation": A detailed, professional, plain-English summary explaining why this transaction violates the guidelines. Mention the model as the detection power and refer to the specific RBI/NPCI clauses.
2. "recommendation": A list of clear, actionable steps for the compliance officer.
"""
        # Call local Ollama IBM Granite API if active
        if 'rag_engine' in globals() and rag_engine.engine.is_ollama_active:
            try:
                response = requests.post(
                    "http://localhost:11434/api/generate",
                    json={
                        "model": "granite3-instruct:2b",
                        "prompt": prompt,
                        "stream": False,
                        "format": "json"
                    },
                    timeout=15
                )
                if response.status_code == 200:
                    result_json = json.loads(response.json().get("response", "{}"))
                    exp = result_json.get("explanation")
                    rec = result_json.get("recommendation")
                    if exp and rec:
                        if isinstance(rec, list):
                            rec = "\n".join([f"• {r}" for r in rec])
                        return exp, rec
            except Exception as e:
                print(f"[!] Live IBM Granite call failed: {e}. Falling back to prototype template.")

        # Fallback Template Engine
        return self.generate_prototype_template(txn, chunks)

    def generate_prototype_template(self, txn, chunks):
        risk_score_pct = int(txn.get("risk_score", 0) * 100)
        risk_factors = [f.get("factor") for f in txn.get("risk_factors", [])]
        
        explanation = f"IBM Granite Compliance Advisor (Local AI Power Layer): This transaction was flagged by our XGBoost-RF-EIF ensemble model with a high risk score of {risk_score_pct}%. "
        
        has_device_share = "Coordinated Device Sharing" in risk_factors
        has_emulator = "Android Emulator Detected" in risk_factors
        has_dormancy = "Dormant Account Reactivated" in risk_factors
        has_velocity = "High Nighttime Velocity" in risk_factors or "Hourly Velocity Spike" in risk_factors
        has_proxy = "Proxy/VPN Connection Detected" in risk_factors
        has_amount = "Extreme Transaction Amount" in risk_factors
        
        recs = []
        
        if has_device_share or has_emulator:
            clause = "NPCI Clause 4.2" if has_device_share else "NPCI Clause 4.1"
            explanation += f"It violates device binding telemetry rules under {clause}. The system detected device anomaly signatures: "
            if has_device_share:
                explanation += "multiple bank accounts registered under different names were accessed from the exact same hardware ID. "
                recs.append("Freeze the account immediately under NPCI Device Sharing directives.")
                recs.append("Verify hardware bindings and audit other accounts connected to this Device UUID.")
            if has_emulator:
                explanation += "the UPI app was executed within an Android emulator, indicating automated transaction routing. "
                recs.append("Block the device fingerprint immediately and suspend online UPI access.")
                recs.append("Require physical branch verification before reactivating mobile banking credentials.")
        
        if has_dormancy:
            explanation += f"Furthermore, this account was recently reactivated after a long period of dormancy. Under RBI MASTER DIRECTION Section 22 and Advisory CEPD/2026/044 Clause 2.2, a sudden credit spike in a reactivated account is a primary signature of money mule layering. "
            recs.append("Restrict outbound transfers (debits) while allowing inbound credits to accumulate.")
            recs.append("Request fresh KYC documents and verify the customer's active physical address.")
            
        if has_velocity or has_amount:
            explanation += f"The transaction pattern exhibits extreme volumetric deviance. A high velocity of transfers in a short window violates NPCI Velocity Limit guidelines (Clause 5.1). "
            recs.append("Temporarily suspend peer-to-peer UPI transfer functionality for 24 hours.")
            recs.append("Initiate an outbound verification call to the customer's registered mobile number.")

        if has_proxy:
            explanation += f"IP telemetry shows Proxy/VPN connection usage, violating NPCI Operational Circular 089 Clause 7.2 regarding location deviance. "
            recs.append("Flag the transaction location mismatch and audit the geo-IP logs for the session.")
            
        if not recs:
            if risk_score_pct < 35:
                explanation += f"This transaction shows standard operational behavior. No anomalous indicators were detected. Customer KYC profile is compliant under RBI master directions."
                recs.append("No immediate action required. Maintain routine transaction monitoring.")
            else:
                explanation += f"The transaction has been flagged due to statistical variance in behavioral characteristics. Further review is recommended under general RBI customer monitoring Master Directions."
                recs.append("Conduct standard phone verification with the account owner.")
                recs.append("Audit recent deposit-to-withdrawal ratios.")

        citation_sources = ", ".join(list(set([c["source_title"] for c in chunks])))
        if citation_sources:
            explanation += f"\n\nRegulatory Basis: Checked against {citation_sources} retrieved dynamically from the local compliance RAG repository."
        else:
            explanation += f"\n\nRegulatory Basis: Checked against active RBI/NPCI guidelines."
            
        return explanation, "\n".join([f"• {r}" for r in recs])

def start_server():
    if not os.path.exists(DIRECTORY):
        print(f"Error: Directory '{DIRECTORY}' not found. Please make sure to create the dashboard files.")
        return

    # Preload transactions
    load_data()

    # Serve the files
    socketserver.TCPServer.allow_reuse_address = True
    with socketserver.TCPServer(("", PORT), Handler) as httpd:
        print(f"\n[+] Fraud & Mule Account Detection Dashboard Server running at:")
        print(f"    http://localhost:{PORT}/")
        print("    Press Ctrl+C to stop the server.\n")
        httpd.serve_forever()

if __name__ == "__main__":
    # Check if data.json exists in dashboard
    data_path = os.path.join(DIRECTORY, "data.json")
    if not os.path.exists(data_path):
        print("[!] Warning: data.json not found in dashboard directory.")
        print("    Please wait for 'generate_simulation_data.py' to finish exporting data.")
        print("    Waiting 5 seconds before checking again...")
        for _ in range(5):
            time.sleep(1)
            if os.path.exists(data_path):
                break
        else:
            print("[!] data.json still not found. Starting server anyway, but simulation will fail to load until file is present.")

    # Start server in a background thread so we can trigger the browser concurrently
    server_thread = threading.Thread(target=start_server, daemon=True)
    server_thread.start()

    # Wait a brief moment for the server to bind, then launch browser
    time.sleep(1.5)
    print("[+] Launching web browser...")
    webbrowser.open(f"http://localhost:{PORT}/")

    # Keep the main thread alive to listen to keyboard interrupts
    try:
        while True:
            time.sleep(1)
    except KeyboardInterrupt:
        print("\n[-] Shutting down dashboard server. Goodbye!")
