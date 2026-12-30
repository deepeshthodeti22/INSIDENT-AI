# AI and external-service usage

- Development: an AI coding assistant generated and tested source code and documentation. Human review remains appropriate before public release.
- Runtime: one optional user-configured OpenAI-compatible LLM endpoint. No hosted IncidentAI backend, model training, telemetry configuration or active network scanning is included.
- Sending data requires the UI opt-in checkbox or `--use-llm`, plus endpoint credentials and a model name. Offline mode does not call a model.
- Data sent: redacted incident summary, source catalogue, selected redacted snippets, typed intermediate findings and tool results. The planner does not receive source bodies.
- Runtime stages: Planner, diagnosis with read-only retrieval tools, Assessor and Recommendation. Each is bounded by Pydantic AI usage limits and a stage timeout.
- Usage output: model identifier, reported response model version when supplied, prompt version, reported input/output token totals, tool-call total and endpoint origin. Unknown token totals remain null instead of fabricated.
- Audit output: workflow transitions, operations, evidence IDs, warnings and concise assessment results. Despite the requested filename `reasoning_trace.jsonl`, it contains no hidden chain-of-thought or raw model message dump.
- Tests use synthetic data, fixture clients and Pydantic AI TestModel. They do not establish real-provider diagnostic quality, cost or latency.
- Redaction is best effort. Do not enable external access for sensitive inputs until reviewed. Provider privacy, retention and billing are governed by the chosen provider.

Architectural references: https://github.com/NVIDIA/NOCA, https://github.com/pydantic/pydantic-ai, https://github.com/PySide/pyside-setup. NOCA is not a dependency and no NOCA code was copied.
