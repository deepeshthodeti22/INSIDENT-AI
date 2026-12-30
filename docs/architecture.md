# Architecture map

```mermaid
flowchart TD
    UI[PySide6 desktop] --> Worker[Worker thread / Orchestrator]
    Worker --> Policy[Path policy and budgets]
    Policy --> Investigator[Read-only tools]
    Investigator --> Registry[Redacted evidence registry]
    Registry --> SQLite[(SQLite)]
    Worker --> Planner[Planner: summary and catalogue]
    Planner --> Retrieval[TF-IDF retrieval]
    Registry --> Retrieval
    Retrieval --> Diagnosis[Typed diagnosis]
    Diagnosis --> Assessor[Deterministic citation checks + semantic assessor]
    Assessor --> Proposal[Recommendation proposal]
    Proposal --> Human[Approve / Reject / Request Revision]
    Human --> Record[Record decision only]
    Record --> Reports[JSON / Markdown / audit / usage]
```

No edge leads to remediation execution. Offline and failure paths route the evidence registry directly to an inconclusive manual-review package. `schemas/__init__.py` owns shared strict model definitions; schema-specific modules re-export them. `storage/database.py` owns the parameterized SQLite repository and schema version 1. `core/orchestrator.py` alone controls stage progression.
