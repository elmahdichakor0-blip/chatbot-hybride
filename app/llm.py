import os
import httpx
from dotenv import load_dotenv

load_dotenv()

SYSTEM_PROMPT = (
    "Tu es un assistant support e-commerce strictement ancré dans les preuves fournies. "
    "Réponds en français, de manière concise et factuelle, uniquement à partir du CONTEXTE RAG "
    "et des RÉSULTATS D'OUTILS. N'invente jamais de chiffre, de délai ou de règle. "
    "Si l'information manque, réponds exactement : « Informations insuffisantes dans les sources disponibles. »"
)


def _fallback_grounded_answer(
    rag_chunks: list[dict], tool_records: list[dict]
) -> str:
    parts: list[str] = []

    if tool_records:
        parts.append("Données structurées récupérées :")
        for rec in tool_records:
            if rec["status"] == "ok" and rec.get("result"):
                parts.append(f"- {rec['tool_name']} : {rec['result']}")
            elif rec["status"] == "not_found":
                parts.append(f"- {rec['tool_name']} : aucun enregistrement trouvé.")
            else:
                parts.append(f"- {rec['tool_name']} : erreur d'exécution.")

    if rag_chunks:
        parts.append("Éléments documentaires pertinents :")
        for chunk in rag_chunks:
            excerpt = chunk["text"].replace("\n", " ").strip()
            parts.append(f"- [{chunk['source']} | score={chunk['score']}] {excerpt}")

    if not parts:
        return "Informations insuffisantes dans les sources disponibles."

    return "\n".join(parts)


def generate_answer(
    query: str, rag_chunks: list[dict], tool_records: list[dict]
) -> str:
    api_key = os.getenv("LLM_API_KEY", "").strip()
    base_url = os.getenv("LLM_BASE_URL", "https://api.openai.com/v1").rstrip("/")
    model = os.getenv("LLM_MODEL", "gpt-4o-mini").strip()

    if not api_key:
        return _fallback_grounded_answer(rag_chunks, tool_records)

    context_blocks: list[str] = []
    if tool_records:
        context_blocks.append(f"RÉSULTATS D'OUTILS :\n{tool_records}")
    if rag_chunks:
        docs_text = "\n\n".join(
            f"[{c['source']} | {c['chunk_id']} | score={c['score']}]\n{c['text']}"
            for c in rag_chunks
        )
        context_blocks.append(f"CONTEXTE RAG :\n{docs_text}")

    user_content = (
        f"Question : {query}\n\n"
        + "\n\n".join(context_blocks)
        + "\n\nRéponds uniquement à partir des éléments ci-dessus."
    )

    try:
        with httpx.Client(timeout=20.0) as client:
            resp = client.post(
                f"{base_url}/chat/completions",
                headers={"Authorization": f"Bearer {api_key}"},
                json={
                    "model": model,
                    "temperature": 0.0,
                    "messages": [
                        {"role": "system", "content": SYSTEM_PROMPT},
                        {"role": "user", "content": user_content},
                    ],
                },
            )
            resp.raise_for_status()
            return resp.json()["choices"][0]["message"]["content"].strip()
    except Exception:
        return _fallback_grounded_answer(rag_chunks, tool_records)