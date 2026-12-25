---
name: ai-engineer-pro
description: 'Applied AI and ML engineering workflows: LLM evaluation harnesses (golden datasets, LLM-as-a-judge, latency/cost benchmarking), production RAG architectures (chunking, hybrid search, reranking, Recall@k), structured outputs and tool-calling agents, fine-tuning (LoRA/QLoRA, Hugging Face), local model serving (Ollama/GGUF), building custom MCP servers, and AI guardrails. Use when designing, evaluating, or productionizing AI systems, agents, RAG pipelines, or MCP servers.'
---
# AI Engineer Pro

Use this skill for rigorous applied AI engineering. (For Gemini SDK specifics, combine with `gemini-api-dev` and `gemini-embeddings-rag`; for Antigravity SDK, combine with `google-antigravity-sdk`.)

## 1. Environment Check & Auto-Bootstrap

```bash
python3 -c "import pydantic, tiktoken, mcp, google.genai, openai, huggingface_hub" 2>/dev/null \
  || pip install -q pydantic tiktoken mcp google-genai openai huggingface-hub scikit-learn markitdown
```

## 2. Core AI Engineering Workflows

### A. Prompt Engineering & Structured Outputs
- Always separate **system instructions**, **few-shot examples**, and **untrusted user data** (use XML delimiters like `<document>...</document>`).
- Enforce strict JSON schemas via **Pydantic** + provider structured-output modes rather than brittle regex parsing.
- Version prompts alongside code (e.g., `prompts/v1_classifier.md`) and track model IDs explicitly.

### B. Evaluation-Driven Development (Build Evals Before Tuning)
Never iterate on prompts or RAG blindly:
1. Build a **golden dataset** (`evals/dataset.jsonl`) with 20-100 representative cases including edge cases & adversarial inputs.
2. Separate **deterministic checks** (schema validity, latency, token cost, exact match, citation presence) from **LLM-as-a-judge** rubrics (faithfulness, relevance, groundedness on a 1-5 scale with explicit criteria).
3. Log per-run metrics (`accuracy`, `p50/p95 latency`, `cost/1k requests`) in JSON/CSV so prompt/model changes are quantitatively compared.

### C. Production RAG Architecture
- **Ingestion**: Use `markitdown` (Microsoft open-source) to cleanly convert PDFs, DOCX, PPTX, and Excel files to structured Markdown before chunking.
- **Chunking**: Respect document structure (headings/sections), target 300-600 tokens with 10-15% overlap, and attach metadata (`source`, `page`, `section`, `updated_at`).
- **Retrieval**: Prefer **hybrid search** (BM25 lexical + dense embeddings) + **cross-encoder reranking** for top-k precision.
- **Metrics**: Measure retrieval (`Recall@5`, `MRR`) independently from generation (`Faithfulness`, `Answer Relevance`).

### D. Fine-Tuning & Local Deployment
- Only fine-tune when prompt engineering + few-shot + RAG hits a ceiling (style consistency, domain classification, latency/cost compression).
- Curate high-signal instruction/DPO datasets, audit for leakage/duplicates, and use LoRA/QLoRA (`peft` + `trl`) with held-out validation splits.
- For free local inference on personal hardware, export to GGUF and serve via **Ollama** or **vLLM**.

### E. Building Custom MCP Servers (Python `mcp`)
Build lightweight, typed MCP tools so Antigravity or any MCP client can call your custom APIs/databases:
```python
from mcp.server.fastmcp import FastMCP
mcp = FastMCP("my-custom-tools")

@mcp.tool()
def summarize_metric(name: str, values: list[float]) -> dict:
    """Compute basic stats for a named metric."""
    return {"name": name, "count": len(values), "mean": sum(values) / max(len(values), 1)}

if __name__ == "__main__":
    mcp.run()
```
Validate MCP servers cleanly with unit tests on tool handlers and inspect schemas before registering in `mcp_config.json`.