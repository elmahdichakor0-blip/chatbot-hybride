import re
from typing import Any


def clean_utf8_text(text: str) -> str:
    # Corrige d'éventuelles séquences \uXXXX littérales ou artefacts connus
    fixed = text.replace("rù00e9", "é")
    if re.search(r"\\u[0-9a-fA-F]{4}", fixed):
        try:
            fixed = fixed.encode("utf-8").decode("unicode_escape")
        except UnicodeDecodeError:
            pass
    return fixed


def build_grounded_answer(
    query: str,
    route: str,
    tool_calls: list[dict[str, Any]],
    citations: list[dict[str, Any]],
) -> tuple[str, str]:
    tool_lines: list[str] = []
    has_not_found_customer = False

    for call in tool_calls:
        name = call.get("tool_name")
        status = call.get("status")
        res = call.get("result")
        if name == "get_customer_by_id" and status == "not_found":
            has_not_found_customer = True
            cid = call.get("arguments", {}).get("customer_id")
            tool_lines.append(f"- get_customer_by_id({cid}) : introuvable en base")
        elif status == "ok":
            tool_lines.append(f"- {name} : {res}")

    doc_lines: list[str] = []
    for cit in citations:
        excerpt = clean_utf8_text(str(cit.get("text", cit.get("excerpt", "")))).strip()
        source = cit.get("source", "source")
        score = cit.get("score", 0.0)
        doc_lines.append(f"- [{source} | score={score}] {excerpt}")

    if route == "tool":
        if has_not_found_customer:
            return "insufficient_evidence", "\n".join(tool_lines)
        if not tool_lines:
            return "insufficient_evidence", "Informations insuffisantes dans les sources disponibles."
        answer = "Données structurées récupérées :\n" + "\n".join(tool_lines)
        return "answered", answer

    if route == "rag":
        if not doc_lines:
            return "insufficient_evidence", "Informations insuffisantes dans les sources disponibles."
        answer = "Éléments documentaires pertinents :\n" + "\n".join(doc_lines)
        return "answered", answer

    # route == "hybrid"
    if has_not_found_customer and not doc_lines:
        return "insufficient_evidence", "\n".join(tool_lines)
    if not tool_lines and not doc_lines:
        return "insufficient_evidence", "Informations insuffisantes dans les sources disponibles."

    parts: list[str] = []
    if tool_lines:
        parts.append("Données structurées récupérées :\n" + "\n".join(tool_lines))
    if doc_lines:
        parts.append("Éléments documentaires pertinents :\n" + "\n".join(doc_lines))
    return "answered", "\n".join(parts)