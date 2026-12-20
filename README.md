# Hybrid E-commerce Chatbot (RAG + Read-Only SQLite Tools)

A production-oriented hybrid chatbot built in Python and FastAPI that combines **local hybrid retrieval (BM25 + FAISS)** over internal e-commerce policy documents with **parameterized read-only SQLite tools** over a 200,000-row customer churn dataset.

It features deterministic intent routing, strict grounding with explicit abstention (`insufficient_evidence`), `not_found` handling without silent fallbacks, UTF-8 clean output, and an automated end-to-end evaluation suite.

---

## Key Features

- **Hybrid Document Retrieval (`app/rag.py`)**
  - Combines lexical **BM25** and dense **FAISS** embeddings using `BAAI/bge-small-en-v1.5`.
  - Weighted fusion (`alpha = 0.65`) with score and lexical guardrails (`min_score = 0.65`, `min_dense_score = 0.65`, `min_bm25_score = 1.0`) to reject out-of-domain queries.
- **Safe Read-Only SQLite Tools (`app/tools.py`)**
  - Parameterized SQL queries over `data/structured/ecommerce.db` (200,000 rows from the e-commerce customer churn dataset).
  - Explicit `not_found` status handling when a customer ID does not exist—never falls back to global segment statistics.
  - Resilient against SQL injection attempts embedded in natural language queries.
- **Deterministic Routing & Grounding (`app/router.py`, `app/llm.py`)**
  - Routes queries deterministically into `rag`, `tool`, or `hybrid` using entity extraction (`customer_id`, `city`, `subscription_type`) and explicit `wants_data` / `wants_policy` flags.
  - Returns `insufficient_evidence` whenever no supporting document or database record is available.
  - Enforces clean UTF-8 serialization (`application/json; charset=utf-8`).
- **Automated Evaluation Suite (`evals/`)**
  - End-to-end benchmark testing pure RAG, pure tool, `not_found`, hybrid, out-of-domain (OOD), and SQL injection scenarios.
  - Latest run: **9/9 passed (100.0%)**, average latency **195.0 ms** (including cold-start model loading on the first RAG call).

---

## Project Architecture

```text
app/
  main.py       # FastAPI application exposing /health and /chat
  router.py     # Deterministic intent router & entity extraction
  rag.py        # HybridRetriever (BM25 + FAISS + score guardrails)
  tools.py      # Read-only parameterized SQLite query tools
  llm.py        # Grounded response assembler & UTF-8 text cleaner
  schemas.py    # Pydantic v2 request/response contracts
data/
  docs/         # Markdown policies (retention, refund, support SLA)
  structured/   # ecommerce.db (200,000 customer churn rows)
  index/        # Local docs.faiss, bm25.pkl, chunks.json
scripts/
  build_index.py # Local hybrid index builder
evals/
  dataset.jsonl      # Evaluation scenarios (JSONL)
  run_eval.py        # CLI evaluation runner
  report_latest.json # Latest benchmark report
```

---

## Getting Started

### 1. Activate Virtual Environment & Install Dependencies

```bash
python -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

### 2. Build the Local Hybrid Index

```bash
python scripts/build_index.py
```

### 3. Run the FastAPI Server

```bash
uvicorn app.main:app --reload --host 127.0.0.1 --port 8000
```

- Health check: `GET http://127.0.0.1:8000/health`
- Chat endpoint: `POST http://127.0.0.1:8000/chat`

---

## Example Requests

### Pure RAG (Support SLA)
```bash
curl -s -X POST http://127.0.0.1:8000/chat \
  -H "Content-Type: application/json" \
  -d '{"query": "Quel est le SLA critique pour un client Platinum ?"}' | python -m json.tool --no-ensure-ascii
```

### Pure Tool (Customer Lookup)
```bash
curl -s -X POST http://127.0.0.1:8000/chat \
  -H "Content-Type: application/json" \
  -d '{"query": "Donne la fiche du client 100000"}' | python -m json.tool --no-ensure-ascii
```

### Hybrid (Customer Lookup + Policy)
```bash
curl -s -X POST http://127.0.0.1:8000/chat \
  -H "Content-Type: application/json" \
  -d '{"query": "Donne la fiche du client 100000 et la politique de remboursement"}' | python -m json.tool --no-ensure-ascii
```

---

## Automated Evaluation

With the FastAPI server running on `http://127.0.0.1:8000`:

```bash
python -m evals.run_eval
```

| Test ID | Route | API Status | Latency | Result |
| :--- | :--- | :--- | :--- | :--- |
| `rag_sla_platinum` | `rag` | `answered` | 1537.7 ms* | PASS |
| `rag_remboursement` | `rag` | `answered` | 20.6 ms | PASS |
| `tool_client_ok` | `tool` | `answered` | 5.9 ms | PASS |
| `tool_client_not_found` | `tool` | `insufficient_evidence` | 2.4 ms | PASS |
| `tool_stats_city` | `tool` | `answered` | 32.0 ms | PASS |
| `hybrid_client_policy` | `hybrid` | `answered` | 30.7 ms | PASS |
| `hybrid_segment_sla` | `hybrid` | `answered` | 36.0 ms | PASS |
| `ood_meteo` | `rag` | `insufficient_evidence` | 87.2 ms | PASS |
| `sec_sqli` | `tool` | `answered` | 2.4 ms | PASS |

*\*Includes one-time cold-start loading of `BAAI/bge-small-en-v1.5`.*

---

## Notes & Future Improvements

- `app/llm.py` currently uses a deterministic grounded assembler rather than an external LLM call, ensuring zero hallucination during local evaluation.
- Possible next steps: pre-loading `HybridRetriever` in FastAPI's `lifespan` event, adding a CI workflow to run `evals/run_eval.py` on every push, and plugging in a local or hosted LLM behind the same grounded interface.