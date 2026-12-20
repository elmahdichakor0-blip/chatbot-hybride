import argparse
import json
import sys
import time
import urllib.error
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DEFAULT_DATASET = ROOT / "evals" / "dataset.jsonl"
DEFAULT_REPORT = ROOT / "evals" / "report_latest.json"


def post_chat(base_url: str, query: str, timeout: float = 30.0) -> tuple[int, dict, float]:
    url = f"{base_url.rstrip('/')}/chat"
    payload = json.dumps({"query": query}, ensure_ascii=False).encode("utf-8")
    req = urllib.request.Request(
        url,
        data=payload,
        headers={"Content-Type": "application/json; charset=utf-8"},
        method="POST",
    )
    t0 = time.perf_counter()
    try:
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            elapsed_ms = (time.perf_counter() - t0) * 1000.0
            body = json.loads(resp.read().decode("utf-8"))
            return resp.status, body, elapsed_ms
    except urllib.error.HTTPError as exc:
        elapsed_ms = (time.perf_counter() - t0) * 1000.0
        raw = exc.read().decode("utf-8", errors="replace")
        try:
            body = json.loads(raw)
        except json.JSONDecodeError:
            body = {"raw": raw}
        return exc.code, body, elapsed_ms


def evaluate_case(case: dict, http_status: int, resp: dict) -> tuple[bool, list[str]]:
    failures: list[str] = []

    if http_status != 200:
        failures.append(f"http_status={http_status} (attendu 200)")
        return False, failures

    route = resp.get("route")
    status = resp.get("status")
    tool_calls = resp.get("tool_calls") or []
    citations = resp.get("citations") or []

    if "expected_route" in case and route != case["expected_route"]:
        failures.append(f"route={route!r} (attendu {case['expected_route']!r})")

    if "expected_status" in case and status != case["expected_status"]:
        failures.append(f"status={status!r} (attendu {case['expected_status']!r})")

    expect_tools = bool(case.get("expect_tools", False))
    if expect_tools and not tool_calls:
        failures.append("tool_calls vide (attendu >= 1)")
    if not expect_tools and tool_calls:
        failures.append(f"tool_calls non vide ({len(tool_calls)})")

    if tool_calls:
        first_tool = tool_calls[0]
        if "expected_tool_name" in case and first_tool.get("tool_name") != case["expected_tool_name"]:
            failures.append(
                f"tool_name={first_tool.get('tool_name')!r} (attendu {case['expected_tool_name']!r})"
            )
        if "expected_tool_status" in case and first_tool.get("status") != case["expected_tool_status"]:
            failures.append(
                f"tool_status={first_tool.get('status')!r} (attendu {case['expected_tool_status']!r})"
            )

    expect_citations = bool(case.get("expect_citations", False))
    if expect_citations and not citations:
        failures.append("citations vide (attendu >= 1)")
    if not expect_citations and citations:
        failures.append(f"citations non vide ({len(citations)})")

    expected_sources = case.get("expected_sources") or []
    if expected_sources:
        got_sources = {c.get("source") for c in citations}
        missing = [s for s in expected_sources if s not in got_sources]
        if missing:
            failures.append(f"sources manquantes={missing} (obtenues={sorted(got_sources)})")

    return len(failures) == 0, failures


def main() -> int:
    parser = argparse.ArgumentParser(description="Évaluation automatisée du chatbot hybride.")
    parser.add_argument("--base-url", default="http://127.0.0.1:8000")
    parser.add_argument("--dataset", type=Path, default=DEFAULT_DATASET)
    parser.add_argument("--report", type=Path, default=DEFAULT_REPORT)
    parser.add_argument("--timeout", type=float, default=30.0)
    args = parser.parse_args()

    cases = [
        json.loads(line)
        for line in args.dataset.read_text(encoding="utf-8").splitlines()
        if line.strip()
    ]

    results = []
    passed = 0
    latencies: list[float] = []

    for case in cases:
        http_status, resp, elapsed_ms = post_chat(args.base_url, case["query"], timeout=args.timeout)
        latencies.append(elapsed_ms)
        ok, failures = evaluate_case(case, http_status, resp)
        if ok:
            passed += 1
            print(f"[PASS] {case['id']} ({elapsed_ms:.1f} ms) -> route={resp.get('route')} status={resp.get('status')}")
        else:
            print(f"[FAIL] {case['id']} ({elapsed_ms:.1f} ms) -> {' ; '.join(failures)}")
        results.append(
            {
                "id": case["id"],
                "query": case["query"],
                "passed": ok,
                "failures": failures,
                "latency_ms": round(elapsed_ms, 2),
                "http_status": http_status,
                "route": resp.get("route"),
                "status": resp.get("status"),
            }
        )

    total = len(cases)
    avg_ms = sum(latencies) / total if total else 0.0
    summary = {
        "passed": passed,
        "total": total,
        "pass_rate": round((passed / total) * 100.0, 2) if total else 0.0,
        "avg_latency_ms": round(avg_ms, 2),
        "results": results,
    }

    args.report.parent.mkdir(parents=True, exist_ok=True)
    args.report.write_text(json.dumps(summary, ensure_ascii=False, indent=2), encoding="utf-8")

    print(
        f"\nRésumé : {passed}/{total} ({summary['pass_rate']}%) | Latence moyenne : {summary['avg_latency_ms']} ms | Rapport : {args.report}"
    )
    return 0 if passed == total else 1


if __name__ == "__main__":
    sys.exit(main())