from fastapi import FastAPI
from app.llm import generate_answer
from app.rag import HybridRetriever
from app.router import route_query
from app.schemas import ChatRequest, ChatResponse, Citation, ToolCallRecord
from app.tools import get_customer_by_id, get_segment_stats

app = FastAPI(title="Chatbot Hybride E-commerce", version="1.0.0")
retriever = HybridRetriever()


@app.get("/health")
def health() -> dict[str, str]:
    return {"status": "ok"}


@app.post("/chat", response_model=ChatResponse)
def chat(req: ChatRequest) -> ChatResponse:
    route, params = route_query(req.query)
    citations: list[Citation] = []
    rag_chunks: list[dict] = []
    tool_calls: list[ToolCallRecord] = []

    if route in ("tool", "hybrid"):
        try:
            if params["customer_id"] is not None:
                cid = params["customer_id"]
                data = get_customer_by_id(cid)
                tool_calls.append(
                    ToolCallRecord(
                        tool_name="get_customer_by_id",
                        arguments={"customer_id": cid},
                        status="ok" if data else "not_found",
                        result=data,
                    )
                )
            elif params["city"] or params["subscription_type"] or route == "tool":
                stats = get_segment_stats(
                    city=params["city"],
                    subscription_type=params["subscription_type"],
                )
                tool_calls.append(
                    ToolCallRecord(
                        tool_name="get_segment_stats",
                        arguments={
                            "city": params["city"],
                            "subscription_type": params["subscription_type"],
                        },
                        status="ok",
                        result=stats,
                    )
                )
        except Exception as exc:
            return ChatResponse(
                status="tool_error",
                route=route,
                answer=f"Erreur lors de l'appel à l'outil SQLite : {exc}",
                tool_calls=tool_calls,
            )

    if route in ("rag", "hybrid"):
        rag_chunks = retriever.search(req.query, top_k=req.top_k)
        citations = [
            Citation(
                chunk_id=c["chunk_id"],
                source=c["source"],
                score=c["score"],
                excerpt=c["text"][:220].replace("\n", " ").strip(),
            )
            for c in rag_chunks
        ]

    has_ok_tool = any(t.status == "ok" for t in tool_calls)
    has_rag = len(rag_chunks) > 0

    if not has_ok_tool and not has_rag:
        return ChatResponse(
            status="insufficient_evidence",
            route=route,
            answer="Informations insuffisantes dans les sources disponibles.",
            citations=citations,
            tool_calls=tool_calls,
        )

    answer = generate_answer(
        query=req.query,
        rag_chunks=rag_chunks,
        tool_records=[t.model_dump() for t in tool_calls],
    )

    return ChatResponse(
        status="answered",
        route=route,
        answer=answer,
        citations=citations,
        tool_calls=tool_calls,
    )