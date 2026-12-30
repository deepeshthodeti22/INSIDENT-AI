ALLOWED_TOOLS = frozenset({
    'search_logs', 'read_text_file', 'read_json_file', 'read_csv_file',
    'inspect_repository', 'inspect_git_log', 'inspect_git_diff', 'search_repository',
    'build_timeline', 'build_dependency_graph', 'retrieve_similar_evidence', 'detect_anomalies',
})


def require_allowed(operation):
    if operation not in ALLOWED_TOOLS:
        raise PermissionError(f'Operation is not in the read-only allowlist: {operation}')
