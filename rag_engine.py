import os
import re
import requests
from pypdf import PdfReader

# Optional integration of IBM Docling
try:
    from docling.document_converter import DocumentConverter
    HAS_DOCLING = True
except ImportError:
    HAS_DOCLING = False

# Configuration
GUIDELINES_DIR = "guidelines"
OLLAMA_API_URL = "http://localhost:11434"
EMBEDDING_MODEL = "granite3-instruct:2b"

class RAGEngine:
    def __init__(self):
        self.chunks = []
        self.chunk_embeddings = {}
        self.is_ollama_active = False
        self.load_and_chunk_docs()
        self.check_ollama_status()
        if self.is_ollama_active:
            self.precompute_embeddings()

    def load_and_chunk_docs(self):
        """Load PDFs from guidelines folder, extract text, and split into chunks using Docling or PyPDF."""
        if not os.path.exists(GUIDELINES_DIR):
            print(f"[!] Guidelines directory '{GUIDELINES_DIR}' not found.")
            return

        pdf_files = [f for f in os.listdir(GUIDELINES_DIR) if f.endswith(".pdf")]
        for pdf_file in pdf_files:
            filepath = os.path.join(GUIDELINES_DIR, pdf_file)
            try:
                doc_title = pdf_file.replace("_", " ").replace(".pdf", "").upper()
                full_text = ""

                if HAS_DOCLING:
                    print(f"[+] RAG: Parsing {pdf_file} using IBM Docling...")
                    converter = DocumentConverter()
                    result = converter.convert(filepath)
                    full_text = result.document.export_to_markdown()
                else:
                    # Fallback to standard PyPDF
                    reader = PdfReader(filepath)
                    for page in reader.pages:
                        full_text += page.extract_text() + "\n"

                # Split text into compliance chunks
                paragraphs = re.split(r'\n\n|\n(?=[A-Z\s]{4,}:|Section\s\d+|Clause\s\d+)', full_text)
                
                for idx, para in enumerate(paragraphs):
                    clean_para = para.strip()
                    if len(clean_para) > 40:  # Skip tiny fragments
                        self.chunks.append({
                            "id": f"{pdf_file}_{idx}",
                            "source": pdf_file,
                            "source_title": doc_title,
                            "text": clean_para
                        })
            except Exception as e:
                print(f"[!] Error parsing {pdf_file}: {e}")
                
        print(f"[+] RAG: Loaded {len(self.chunks)} compliance chunks from {len(pdf_files)} PDF files.")

    def check_ollama_status(self):
        """Ping local Ollama service to check if it's active."""
        try:
            response = requests.get(f"{OLLAMA_API_URL}/api/tags", timeout=1.5)
            if response.status_code == 200:
                self.is_ollama_active = True
                print("[+] RAG: Local Ollama service detected. Vector search enabled.")
            else:
                self.is_ollama_active = False
        except Exception:
            self.is_ollama_active = False
            print("[-] RAG: Ollama service not running. Falling back to keyword search for prototype.")

    def get_ollama_embedding(self, text):
        """Query local Ollama to get vector embedding using IBM Granite."""
        try:
            response = requests.post(
                f"{OLLAMA_API_URL}/api/embeddings",
                json={"model": EMBEDDING_MODEL, "prompt": text},
                timeout=5
            )
            if response.status_code == 200:
                return response.json().get("embedding")
        except Exception as e:
            print(f"[!] Error generating embedding via Ollama (Granite): {e}")
        return None

    def precompute_embeddings(self):
        """Precompute embeddings for all chunks if Ollama is available."""
        print("[+] RAG: Precomputing vector embeddings for guidelines...")
        success_count = 0
        for chunk in self.chunks:
            embedding = self.get_ollama_embedding(chunk["text"])
            if embedding:
                self.chunk_embeddings[chunk["id"]] = embedding
                success_count += 1
        print(f"[+] RAG: Successfully embedded {success_count}/{len(self.chunks)} chunks.")
        if success_count == 0:
            print("[-] RAG: Failed to generate embeddings. Reverting to keyword fallback.")
            self.is_ollama_active = False

    def cosine_similarity(self, vec_a, vec_b):
        """Calculate cosine similarity between two vectors."""
        if not vec_a or not vec_b or len(vec_a) != len(vec_b):
            return 0.0
        dot_product = sum(a * b for a, b in zip(vec_a, vec_b))
        norm_a = sum(a * a for a in vec_a) ** 0.5
        norm_b = sum(b * b for b in vec_b) ** 0.5
        if norm_a == 0.0 or norm_b == 0.0:
            return 0.0
        return dot_product / (norm_a * norm_b)

    def keyword_search(self, query, num_results=3):
        """Perform simple TF-IDF-like keyword matching on chunks."""
        query_words = set(re.findall(r'\w+', query.lower()))
        
        # Add weights to important banking/fraud terms
        weights = {
            "mule": 3.0, "fraud": 2.0, "device": 3.0, "sharing": 3.0,
            "emulator": 3.5, "velocity": 2.5, "kyc": 3.0, "cdd": 3.0,
            "edd": 3.0, "ip": 2.5, "location": 2.5, "dormant": 3.0,
            "reactivation": 3.0, "layering": 3.0, "night": 2.5, "upi": 2.0
        }
        
        results = []
        for chunk in self.chunks:
            score = 0
            chunk_text_lower = chunk["text"].lower()
            for word in query_words:
                if word in chunk_text_lower:
                    occurrences = chunk_text_lower.count(word)
                    score += occurrences * weights.get(word, 1.0)
            
            if score > 0:
                results.append((chunk, score))
                
        results.sort(key=lambda x: x[1], reverse=True)
        return [item[0] for item in results[:num_results]]

    def retrieve(self, query, num_results=3):
        """Retrieve the top matching chunks for a query."""
        if not self.chunks:
            return []

        if self.is_ollama_active:
            query_embedding = self.get_ollama_embedding(query)
            if query_embedding:
                scores = []
                for chunk in self.chunks:
                    chunk_embedding = self.chunk_embeddings.get(chunk["id"])
                    if chunk_embedding:
                        sim = self.cosine_similarity(query_embedding, chunk_embedding)
                        scores.append((chunk, sim))
                scores.sort(key=lambda x: x[1], reverse=True)
                return [item[0] for item in scores[:num_results]]

        return self.keyword_search(query, num_results)

# Instantiate global engine
engine = RAGEngine()

if __name__ == "__main__":
    results = engine.retrieve("device sharing emulator", num_results=2)
    for i, res in enumerate(results):
        print(f"\nResult {i+1} from {res['source_title']} ({res['source']}):")
        print(res['text'])
