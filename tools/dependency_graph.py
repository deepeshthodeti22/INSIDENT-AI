import networkx as nx


def build_dependency_graph(dependencies):
    if len(dependencies) > 200:
        raise ValueError('Dependency edge budget exceeded.')
    graph = nx.DiGraph()
    for item in dependencies:
        if not all(isinstance(item.get(key), str) and len(item[key]) <= 200 for key in ('source', 'target', 'evidence_id')):
            raise ValueError('Dependencies require source, target and evidence_id.')
        graph.add_edge(item['source'], item['target'], evidence_id=item['evidence_id'])
    return {'nodes': sorted(graph.nodes), 'edges': [{'source': a, 'target': b, **data} for a, b, data in graph.edges(data=True)],
            'is_acyclic': nx.is_directed_acyclic_graph(graph), 'note': 'Supplied dependencies describe relationships, not proven causality.'}
