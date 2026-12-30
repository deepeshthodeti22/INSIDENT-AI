# IncidentAI design document

## Problem and scope

Technical incidents arrive as unfamiliar logs, source snippets, configuration snapshots and metric tables. A useful investigator must distinguish observations from guesses, cite sources, expose missing evidence, and leave control with a human. This hackathon MVP delivers a complete local workflow on Windows: load evidence, investigate, verify, propose, review and export. It never operates an affected service.

## Architecture

PySide6 presents a submission form, progress log, evidence browser, findings and mandatory review panel. A QThread runs the manager without blocking the UI. The manager owns bounded state; the LLM cannot independently mark an investigation complete. Pydantic models constrain inputs and structured stage outputs. SQLite stores redacted records in ten tables; atomic report-file replacements and per-incident archives preserve reviewable outputs.

The workflow uses a narrow Planner–Executor–Assessor pattern inspired by NOCA without integrating its code or infrastructure. The Planner sees incident summary and available source metadata. It proposes competing hypotheses and retrieval queries. The Investigator runs deterministic read-only tools. A typed diagnosis stage may call only registered evidence retrieval/search tools. The Assessor independently checks support for cited claims. A separate recommendation stage prepares a proposal. Deterministic citation checks run before persistence, display and export.

## Investigation workflow

1. Validate selected local inputs and ensure application state does not overlap them.
2. Read bounded UTF-8 snapshots, redact sensitive fields, register evidence and provenance.
3. Inspect safe Git object data when a self-contained repository is supplied.
4. Derive timezone-aware timeline entries and optional supplied dependency relationships; analyze numeric metrics only with sufficient rows.
5. Plan competing hypotheses, retrieve matching snippets, and generate a typed diagnosis if explicitly authorized model access is available.
6. Reject unknown citations and unsupported conclusions. On errors or weak evidence, retain observations and require manual assessment.
7. Prepare remediation, risks, impact, validation and rollback as text proposals only.
8. Export a pending human-review package. Record approval, rejection or revision request without execution.

No key or unavailable endpoint leaves the app operational in evidence-only mode. It does not manufacture a deterministic “AI diagnosis.” Revision requests are persisted for manual follow-up; additional evidence starts another investigation.

## Evidence model

An evidence item contains a random evidence ID, stable source ID, source type/name, redacted path or record reference, optional observed timestamp, retrieval timestamp, bounded snippet, optional similarity score, redaction status and retrieving operation. Structured JSON/CSV inputs are normalized, so record references identify normalized records rather than original physical lines. Claims require nonempty citation lists. The report includes the evidence registry to allow inspection outside the app.

Classification, root cause, causal chain, hypotheses and contradictions are modeled as cited claims. No selected root cause implies zero root-cause confidence. Citation validation establishes registry membership, not semantic correctness. The model-based assessor and human reviewer address that separate question. Confidence is a qualitative model estimate, not calibrated probability.

## ML and graph components

TF-IDF uses a bounded 20,000-feature vocabulary and cosine similarity to rank redacted log lines and source snippets. Scores describe lexical overlap, not truth. The generic index accepts any evidence record, including archived incident summaries when explicitly supplied as inputs. Cross-incident automatic memory is intentionally absent.

Isolation Forest runs deterministically with a fixed seed only for at least 30 finite numeric metric rows. Fewer rows produce an explicit skipped status. The detector flags candidate anomalous rows; baseline representativeness must be checked by the reviewer and anomalies never independently prove root cause.

NetworkX builds a directed graph from supplied source/target relationships, reports acyclicity and exports nodes and edges with evidence citations. Dependencies support context, not automatic causal inference. The timeline sorts recognized timezone-aware ISO timestamps; unknown timestamps are omitted instead of invented.

## Safety model

The tool allowlist has no write/delete/terminal operations. Exact file selection grants no adjacent-file access. Canonical path checks reject escapes, traversal, alternate streams, network paths and linked files/directories. File, directory, record, graph, token, request and tool budgets bound work. Git reads object data; external diffs, filters, hooks and mutations are not invoked. Application state/report writes are separate from source reads.

All source text and model output receive best-effort redaction. Untrusted evidence is serialized as data with explicit agent instructions. The app displays plain text, never executes source instructions, and has no remediation interface. Model exception details are reduced to error classes to avoid credential echoes. The configured endpoint is the only application network destination, and sending data is explicitly opt-in.

These are application controls for stable local snapshots, not an OS isolation boundary. Regex redaction cannot recognize every PII category. Model injection can still bias conclusions. The application therefore requires human review and makes no guarantee of diagnostic correctness.

## Evaluation and limitations

pytest covers safety boundaries, invalid data, evidence integrity, ML behavior, persisted approvals, report generation and offline end-to-end investigations. Pydantic AI's TestModel verifies structured-output wiring without network calls; fixture clients exercise false-alarm and rejection paths. Synthetic incidents cover five classes and a previously unseen sensor failure. These tests validate software behavior, not real-model accuracy. A configured production model should be evaluated separately on held-out incidents.

The MVP omits live integrations, automatic workflow resume, graph visualization, encrypted state, calibrated confidence and automated revision loops. Repository history and inputs are deliberately bounded. Token counts are provider-reported when available. Reports and traces retain observable verification findings rather than hidden model reasoning. Windows packaging is a PyInstaller one-directory distribution with dynamically loaded dependencies and third-party notices.
