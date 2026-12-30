# Workbench UI and investigation-scope update

## Result

A dark operations workbench now provides a case summary, persistent notices, numbered workspace tabs, a monospace event log and evidence inspector, readable findings and a separate human-review surface. Source text remains inert plain text; no terminal or command executor was added. Intake provides multi-select removal, scan preview, explicit limits and scrolling on shorter windows. Keyboard shortcuts respect running-worker guards and disabled controls. External model access remains unchecked by default.

## Reported defects

| Issue | Cause | Change |
| --- | --- | --- |
| Stale details after changing investigations | Table replacement retained the current row, detail text or filter, especially with equal row counts | Reset all selection state while signals are blocked. Empty search results clear details. Saved notes and event logs refresh when reopening cases. |
| Packaged example rejected | Any ancestor named dist/build triggered exclusion | Explicitly selected source snapshots inside those ancestors are allowed. Generated descendants remain blocked; selecting a broad dist root still fails. Sensitive directories, links and traversal remain blocked. |
| 600-item truncation and prior export included | First sources monopolized the record budget; exported reports were treated as new inputs | Keep the 600-record limit, share capacity across sources and evenly sample overlong files with original line references. Display and export coverage and exclusions. Exclude output directories, standard report names and renamed exports recognized by structure. |
| Invisible export confirmation | Success appeared only in the bottom status bar | Persistent, selectable banner names all four output types, destination and archive location. Switching cases resets it. |

## Safeguards and limitations

Partial coverage (omitted records, shortened snippets or failed input/analysis operations) disables model diagnosis and requires manual assessment. Sampling is a bounded cross-section, not a full scan or anomaly-ranking algorithm. Capacity may remain unused after a small final source. Narrow the scope for complete coverage. Coverage and exclusions are included in JSON and Markdown.

Export checks retain the active investigation's original inputs even if the form changes. Reopened packages contain redacted paths; exports from them are restricted to the application's outputs directory because original source permissions cannot safely be reconstructed. Approval records a decision and cannot execute remediation. No networking or execution tools were added.

## Verification

- **40 pytest tests passed**, including existing safeguards and five new regressions for evidence reset, packaged paths, renamed exports, bounded sampling/model blocking and persistent export confirmation.
- Source desktop smoke test passed with real widgets, worker-thread investigation and revision recording. Intake, Evidence, Findings and Review screenshots were captured and visually checked.
- Source and existing packaged schema-change examples produced five identical evidence snippets with complete coverage. This read the example files with source Python; it did not launch an executable.
- Dependencies were reused. No package installation or external project-data transmission occurred.
- A separate IncidentAI-Workbench candidate is built without replacing the previous distribution. A newly built executable will not be launched without permission. Build success is not runtime verification.
- Live-provider LLM diagnosis remains untested because no provider was configured. Test-model checks do not establish diagnostic accuracy.

Screenshots: Findings (local-only screenshot), Intake (local-only screenshot), Evidence (local-only screenshot), Review (local-only screenshot).

## Candidate build result

`build_windows.ps1 -Name IncidentAI-Workbench` completed successfully after all 40 tests and dependency imports passed. The candidate is `dist/IncidentAI-Workbench/IncidentAI-Workbench.exe`; the original distribution is retained. Reading the candidate bundled example using the source engine also produced five evidence items with complete coverage. The candidate executable itself has not been launched. Permission is required before offline executable startup and packaged-workflow smoke tests.
