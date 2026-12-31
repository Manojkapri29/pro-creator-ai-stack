"""Deterministic evaluation harness for Hybrid RAG and LangGraph AI Agent."""

from __future__ import annotations

import json
import sys
import time
from pathlib import Path
from typing import Any

import numpy as np

KIT_ROOT = Path(__file__).resolve().parent.parent
if str(KIT_ROOT) not in sys.path:
    sys.path.insert(0, str(KIT_ROOT))

from agent.workflow import run_agent
from mcp_server.server import eval_score_answer
from rag.hybrid_rag import build_default_index


def run_eval(dataset_path: Path | None = None, output_path: Path | None = None) -> dict[str, Any]:
    ds_path = dataset_path or (KIT_ROOT / "evals" / "dataset.jsonl")
    cases = [
        json.loads(line)
        for line in ds_path.read_text(encoding="utf-8").splitlines()
        if line.strip()
    ]
    index = build_default_index()

    results: list[dict[str, Any]] = []
    latencies: list[float] = []
    rag_cases = 0
    rag_hits = 0

    for case in cases:
        t0 = time.perf_counter()
        out = run_agent(case["query"], index=index, use_llm=False)
        elapsed_ms = (time.perf_counter() - t0) * 1000
        latencies.append(elapsed_ms)

        score = eval_score_answer(
            answer=str(out["answer"]),
            expected_keywords=case["expected_keywords"],
            must_cite=bool(case["must_cite"]),
        )

        section_hit: bool | None = None
        if case["expected_section"]:
            rag_cases += 1
            retrieved_sections = [str(c["section"]) for c in out["citations"]]  # type: ignore[index]
            section_hit = case["expected_section"] in retrieved_sections
            if section_hit:
                rag_hits += 1

        passed = bool(score["passed"]) and (section_hit if section_hit is not None else True)
        results.append(
            {
                "id": case["id"],
                "intent": out["intent"],
                "passed": passed,
                "section_hit": section_hit,
                "keyword_score": score["keyword_score"],
                "has_citation": score["has_citation"],
                "latency_ms": round(elapsed_ms, 2),
                "missing_keywords": score["missing_keywords"],
            }
        )

    passed_count = sum(1 for r in results if r["passed"])
    report = {
        "total_cases": len(results),
        "passed_cases": passed_count,
        "pass_rate": round(passed_count / len(results), 3) if results else 0.0,
        "recall_at_3": round(rag_hits / rag_cases, 3) if rag_cases else None,
        "p50_latency_ms": round(float(np.percentile(latencies, 50)), 2) if latencies else 0.0,
        "p95_latency_ms": round(float(np.percentile(latencies, 95)), 2) if latencies else 0.0,
        "cases": results,
    }

    if output_path is not None:
        output_path.parent.mkdir(parents=True, exist_ok=True)
        output_path.write_text(json.dumps(report, indent=2), encoding="utf-8")
    return report


if __name__ == "__main__":
    out_file = KIT_ROOT / "evals" / "latest_report.json"
    summary = run_eval(output_path=out_file)
    print(json.dumps({k: v for k, v in summary.items() if k != "cases"}, indent=2))
    if summary["passed_cases"] != summary["total_cases"]:
        sys.exit(1)
