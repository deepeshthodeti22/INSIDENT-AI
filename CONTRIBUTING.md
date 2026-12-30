# Contributing

Use Windows and Python 3.12. Clone the repository, create `.venv`, and install `requirements.txt`. Run `.venv/Scripts/python.exe -m pytest -q` before proposing changes. Keep investigations read-only, preserve source allowlists and redaction, and never connect approval to remediation execution. Use synthetic fixtures only. Include regression tests for behavior changes and describe validation in your pull request.

Run `start.ps1` for the desktop or `build_windows.ps1 -Name IncidentAI-Panda` to build a separate distribution. Never commit `.env`, local incident data, databases, outputs, caches, or build artifacts. Report security concerns privately as described in SECURITY.md.
