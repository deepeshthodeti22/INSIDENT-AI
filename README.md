# IncidentAI

![Panda logo set](app/assets/panda-logo-set.png)

A local Windows desktop application for the IIT Madras FedEx SMART Center Hackathon. IncidentAI collects evidence from unfamiliar technical incidents, prepares a reviewable diagnosis when an LLM is available, and records a human decision. **It has no remediation executor.**

## Download for Windows

Download the ZIP from [GitHub Releases](https://github.com/deepeshthodeti22/INSIDENT-AI/releases/tag/v0.1.0-panda), verify it against SHA256SUMS.txt, and extract the entire folder. Run `IncidentAI-Panda.exe` beside its `_internal` folder. The MVP is unsigned; review its source and limitations before use.

## Quick start

Python **3.12** and a local writable application folder are required. From this directory:

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install --upgrade pip
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\start.ps1
```

Use a Python 3.12 executable explicitly if your default `python` points elsewhere. Activation is optional; scripts use the local environment directly. One-command startup after installation: ` .\start.ps1 `, or `.\.venv\Scripts\python.exe main.py` when PowerShell script execution is restricted.

To reduce download size, the runtime uses the official `pyside6-essentials` distribution (QtCore/QtGui/QtWidgets) and `pydantic-ai-slim[openai]` (the same Pydantic AI API with only the OpenAI provider). Unused Qt add-ons and other provider SDKs are omitted.

The app launches without an API key. It clearly shows **LLM unavailable**, collects real evidence, and exports **manual assessment required**. Offline mode does not pretend to classify an incident or diagnose its cause.

## Example workflow

1. Enter a description, such as “Orders started failing after the 10:02 migration.”
2. Add `examples/schema_change_incident` as a snapshot folder.
3. Optionally configure an endpoint and explicitly enable sending redacted data.
4. Click **Start Investigation**. Progress runs in a worker thread.
5. Review the **Evidence** and **Findings** tabs. Filter by evidence ID to inspect citations.
6. Open **Human review** and Approve, Reject, or Request Revision. A decision is saved; no fix runs. A revision is a recorded request for manual follow-up. Start a new investigation when new evidence is available.
7. Export JSON, Markdown, audit events and usage. **Open saved investigation** reopens a validated approval package after restart.

Offline CLI demonstration:

```powershell
.\.venv\Scripts\python.exe main.py --headless --summary "Orders failed after schema migration" --input examples/schema_change_incident
```

Outputs are stored under `outputs/` beside `main.py` (or the EXE) by default:

```text
approval_packages/approval_package.json
reports/incident_report.md
traces/reasoning_trace.jsonl
usage/usage_declaration.json
incidents/<incident_id>/...  # archived copies; latest paths are also maintained
```

`incidentai.sqlite3` stores incident records, file metadata, evidence, hypotheses, observations, diagnoses, recommendations, audit events, usage and human decisions. Raw credentials are not intentionally stored. The output folder can be selected when exporting; database/report destinations must be separate from investigated snapshots. Set `INCIDENTAI_DATA_DIR` or `--data-dir` for another writable application-state directory.

## LLM configuration

Copy `.env.example` to `.env` beside `main.py` (or beside the packaged EXE). Configure one OpenAI-compatible endpoint:

| Variable | Meaning |
| --- | --- |
| `LLM_BASE_URL` | API base URL, default `https://api.openai.com/v1` |
| `LLM_MODEL` | Provider model identifier; required for model mode |
| `LLM_API_KEY` | Provider credential; never included in reports |
| `INCIDENTAI_DATA_DIR` | Optional writable app-state directory |

Model access is off by default even when configured. Enable the checkbox or pass `--use-llm`. Compatible local servers can use a placeholder API key if their API does not require one. HTTP is permitted only on loopback; remote endpoints require HTTPS. No other external services are used by application code. Provider compatibility requires tool calls and structured outputs; failures fall back to manual assessment. No real paid endpoint is needed for tests.

## Architecture

`PySide6 UI → Orchestrator → Planner → read-only Investigator → Diagnosis → Assessor → Recommendation → human decision → exports`

- The manager owns state, budgets and evidence-backed completion checks.
- Pydantic AI provides typed stages and allowlisted retrieval tool calls. Planner sees only the summary and catalogue. The assessor checks claim support; deterministic checks reject invented citations before display/export.
- TF-IDF/cosine similarity retrieves redacted lines and snippets. NetworkX summarizes supplied dependencies. Isolation Forest flags candidate metric anomalies only with at least 30 numeric rows.
- SQLite and per-incident JSON archives keep review state locally. Each SQLite operation opens its own connection for worker-thread safety.
- Every evidence record identifies source, location, retrieval time, operation, redaction status and evidence ID. A timestamp from a log is distinguished from retrieval time.

The Planner–Executor–Assessor workflow takes architectural inspiration from [NVIDIA/NOCA](https://github.com/NVIDIA/NOCA). No NOCA code, control tools, sandbox, CLI or infrastructure is integrated. Typed agents follow [Pydantic AI](https://github.com/pydantic/pydantic-ai); desktop widgets use [PySide6](https://github.com/PySide/pyside-setup).

## Inputs and incident classes

UTF-8 logs, JSON, CSV, common text configuration and source files, and small local repository snapshots are supported. Examples cover schema changes, API timeouts, authentication failures, data quality and false alarms. These are examples, not a closed classification list: unfamiliar incidents can remain inconclusive.

JSON dependency format: `{"dependencies":[{"source":"gateway","target":"api"}]}`. CSV metrics must have consistent numeric columns; `timestamp`, `time`, `date`, and `id` are excluded from metrics. At least 30 numeric rows are necessary, but not sufficient to establish a representative baseline. The user must verify baseline quality. Smaller inputs explicitly report `anomaly detection skipped: insufficient baseline data`.

## Safety boundaries and limits

- Only explicitly selected files and directories are readable by investigation tools. Adjacent files are not automatically authorized. Traversal, alternate streams, UNC paths, symlinks and junctions are rejected.
- No write, delete, shell, checkout, commit, reset, merge, push, network scanner, deployment or restart tool is exposed to an agent. Git inspection reads object data and uses Python diffs, without external diff drivers. Worktrees, alternates and linked metadata are rejected.
- App-state and report writes are local application operations, separate from investigated snapshots. Approval only inserts a review record; it cannot trigger remediation.
- Source content is untrusted. System instructions, constrained tool schemas, redaction, citation validation and assessor review reduce injection risk. They do not prove that an LLM will interpret every hostile text correctly.
- Redaction covers common keys, passwords, bearer tokens, private keys, emails, phone formats, user-path names and labeled PII. **It cannot identify every secret, personal name or domain-specific identifier. Review sensitive inputs before external use.** Raw inputs remain on disk unchanged; only redacted evidence is persisted by the app.
- Bounds: 100 files, 1 MiB per file, 10 MiB total file reads, 600 evidence items, 140 tool operations, 4 agent stages, 4 provider requests per stage, 6 model tool calls per stage, 90 seconds per stage. Outputs may be truncated; budget events are recorded.
- Use stable, local snapshots. This is an application-level read-only policy, not an OS sandbox against concurrent malicious filesystem changes. No production-grade assurance is claimed.
- Citation existence is checked deterministically; semantic truth and causal conclusions still require human verification. Offline mode deliberately makes no root-cause claims. Isolation Forest is never causal proof.
- Timeline reconstruction uses timezone-aware ISO timestamps; missing or unrecognized timestamps are omitted. Dependency graphs are displayed as node/edge summaries and exported as JSON, without graphical visualization.
- Git history follows at most 20 first-parent commits; diffs compare HEAD with its first parent. Large repositories should be reduced to incident-relevant snapshots. UTF-16 and binary data need conversion outside the app.
- No automatic resume of interrupted model work, multi-user authentication, encrypted database, production deployment, or live log ingestion is provided in this MVP.

## Testing and packaging

Current workbench update: **40 tests passed** on Python 3.12.9; the source desktop smoke test passed; source and packaged example evidence matched. The newly built workbench executable has not been launched pending permission. Original packaged smoke results are historical, not verification of this candidate. See [workbench update](docs/workbench_update.md).

```powershell
.\.venv\Scripts\python.exe -m pytest -q
.\.venv\Scripts\python.exe main.py --smoke-test
.\build_windows.ps1
```

The build runs tests before PyInstaller and produces `dist/IncidentAI/IncidentAI.exe`. Distribute the **entire directory**, including `_internal`, not the EXE alone. A one-directory build preserves dynamic Qt libraries and reduces startup overhead. The EXE is unsigned. Git inspection may require a local Git installation; ordinary file investigations do not.

Tests cover input loading, invalid files, traversal, write/delete denial, redaction, prompt injection handling, retrieval, anomalies, graph/timeline analysis, real Pydantic AI structured-output integration using its test model, assessor rejection, fabricated citations, offline unseen incidents, false-alarm orchestration with a fixture, reports and non-executing approvals. Model fixtures test contracts, **not real-model diagnostic accuracy**. A live endpoint evaluation remains a separate validation step.

## Visual identity

Original panda SVGs, high-resolution PNGs and Windows ICO are in `app/assets`. Regenerate them locally with `create_brand_assets.py`. Machine-specific screenshots are excluded from Git.

## AI/model usage and licenses

This code was developed with an AI coding assistant. Runtime model use is optional and is declared per investigation with endpoint origin, model identifier/version when supplied, prompt version, reported token totals and tool count. Audit traces contain observable events and concise findings, never private chain-of-thought. See [usage declaration](docs/usage_declaration.md).

IncidentAI code is MIT licensed. Third-party licenses remain applicable: PySide6/Qt (LGPL/GPL/commercial options), Pydantic AI/Pydantic (MIT), scikit-learn and NetworkX (BSD), GitPython (BSD), pytest (MIT), PyInstaller (GPL with packaging exception), python-dotenv (BSD), and Python/SQLite terms. See `THIRD_PARTY_LICENSES.md` and distribution license notices. Review Qt redistribution obligations before release.

## Workbench controls and scope

Ctrl+Enter starts a scan; Ctrl+O opens a saved package; Ctrl+E exports; Ctrl+F focuses evidence search. Preview scan lists eligible files and exclusions without contacting a model. Success and partial-coverage notices remain visible above the workspace.

The 600-record cap is shared across sources. Overlong sources are evenly sampled with original record references. Partial coverage disables model diagnosis and requires manual assessment. Coverage and exclusions appear in reports. Generated output folders and recognizable prior exports are excluded. For reopened packages, export destinations are restricted to the application outputs folder because original permissions cannot be recovered from redacted paths.

## Panda release verification

41 tests passed before packaging. The new Panda EXE passed all five bundled examples, partial-coverage/export exclusion checks and desktop startup/shutdown. Existing EXEs and input fixtures were unchanged. Native interactive UI checks remain incomplete; live-provider diagnosis is untested. See CONTRIBUTING.md and SECURITY.md.

## GitHub build workflow

In Actions, choose **Manual Windows build** and select **Run workflow** to run tests and create a Windows artifact on a GitHub-hosted runner. This workflow is manual-only; publishing a commit does not trigger dependency installation.
