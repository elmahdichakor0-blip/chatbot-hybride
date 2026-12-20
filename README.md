# Chatbot Hybride E-commerce (RAG + Outils SQLite)

Chatbot orienté production en français combinant :
- **Recherche hybride locale** : BM25 lexical + FAISS dense (`BAAI/bge-small-en-v1.5`) avec garde-fous de score sur `data/docs/`.
- **Outils SQLite en lecture seule** : requêtes paramétrées sur `data/structured/ecommerce.db` (200 000 lignes) avec gestion explicite `not_found`.
- **Routage déterministe & ancrage** : FastAPI + Pydantic v2, sortie UTF-8 explicite, rejet `insufficient_evidence` hors périmètre.

## Architecture

```text
app/
  main.py       # Endpoints /health et /chat
  router.py     # Routage déterministe (rag | tool | hybrid) & extraction entités
  rag.py        # HybridRetriever (BM25 + FAISS + seuils)
  tools.py      # get_customer_by_id, get_segment_stats (read-only)
  llm.py        # Assemblage ancré + nettoyage UTF-8
  schemas.py    # Contrats Pydantic (ChatRequest, ChatResponse, Citation, ToolCallRecord)
data/
  docs/         # politique_retention.md, politique_remboursement.md, sla_support.md
  structured/   # ecommerce.db
  index/        # docs.faiss, bm25.pkl, chunks.json
evals/
  dataset.jsonl # Jeux de tests (RAG, Tool, Hybride, not_found, OOD, SQLi)
  run_eval.py   # Runner CLI + export report_latest.json