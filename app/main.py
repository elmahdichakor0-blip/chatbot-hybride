from fastapi import FastAPI
from fastapi.responses import JSONResponse

from app.llm import build_grounded_answer, clean_utf8_text
from app.rag import HybridRetriever
from app.router import route_query
from app.schemas import ChatRequest, ChatResponse, Citation, ToolCallRecord
from app.tools import get_customer_by_id, get_segment_stats

app = FastAPI(title="Chatbot Hybride E-commerce", version="0.2.0")

retriever: HybridRetriever | None = None


def get_retriever() -> HybridRetriever:
    global retriever
    if retriever is None:
        retriever = HybridRetriever()
    return retriever


@app.get("/health")
def health() -> dict[str, str]:
    return {"status": "ok"}


@app.post("/chat", response_model=ChatResponse)
def chat(req: ChatRequest) -> ChatResponse:
    route, params = route_query(req.query)
    tool_calls: list[ToolCallRecord] = []
    citations: list[Citation] = []
    raw_docs: list[dict] = []

    if route in ("tool", "hybrid"):
        customer_id = params.get("customer_id")
        city = params.get("city")
        subscription_type = params.get("subscription_type")
        wants_data = bool(params.get("wants_data"))

        if customer_id is not None:
            customer = get_customer_by_id(customer_id)
            if customer is None:
                tool_calls.append(
                    ToolCallRecord(
                        tool_name="get_customer_by_id",
                        arguments={"customer_id": customer_id},
                        status="not_found",
                        result=None,
                    )
                )
            else:
                tool_calls.append(
                    ToolCallRecord(
                        tool_name="get_customer_by_id",
                        arguments={"customer_id": customer_id},
                        status="ok",
                        result=customer,
                    )
                )
        elif wants_data:
            stats_payload = get_segment_stats(
                city=city,
                subscription_type=subscription_type,
            )
            tool_calls.append(
                ToolCallRecord(
                    tool_name="get_segment_stats",
                    arguments={
                        "city": city,
                        "subscription_type": subscription_type,
                    },
                    status="ok",
                    result=stats_payload,
                )
            )

    if route == "hybrid" and not tool_calls:
        route = "rag"

    if route in ("rag", "hybrid"):
        raw_docs = get_retriever().search(req.query, top_k=2)
        for doc in raw_docs:
            clean_txt = clean_utf8_text(doc["text"])
            citations.append(
                Citation(
                    chunk_id=doc["chunk_id"],
                    source=doc["source"],
                    score=doc["score"],
                    excerpt=clean_txt[:260],
                )
            )

    raw_calls = [tc.model_dump() for tc in tool_calls]
    raw_cits = [
        {
            "chunk_id": c.chunk_id,
            "source": c.source,
            "score": c.score,
            "text": clean_utf8_text(
                next((d["text"] for d in raw_docs if d["chunk_id"] == c.chunk_id), c.excerpt)
            )
            if route in ("rag", "hybrid")
            else c.excerpt,
        }
        for c in citations
    ]

    status, answer = build_grounded_answer(
        query=req.query,
        route=route,
        tool_calls=raw_calls,
        citations=raw_cits,
    )

    response = ChatResponse(
        status=status,
        route=route,
        answer=clean_utf8_text(answer),
        citations=citations,
        tool_calls=tool_calls,
    )
    return JSONResponse(
        content=response.model_dump(),
        media_type="application/json; charset=utf-8",
    )