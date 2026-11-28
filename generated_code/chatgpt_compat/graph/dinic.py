from collections import deque

def dinic(graph, source, sink):
    """
    Computes the maximum flow from source to sink using Dinic's algorithm.

    Args:
        graph: Dict[int, list[tuple[int, float]]], adjacency list.
               Each tuple contains (neighbor, capacity).
        source: Source node (int).
        sink: Sink node (int).

    Returns:
        float: Maximum flow from source to sink.
    """
    if source == sink:
        return 0.0

    # Build residual graph.
    residual = {u: {} for u in graph}

    for u in graph:
        for v, capacity in graph[u]:
            if v not in residual:
                residual[v] = {}
            residual[u][v] = residual[u].get(v, 0.0) + float(capacity)
            residual[v].setdefault(u, 0.0)

    max_flow = 0.0
    eps = 1e-12

    while True:
        # BFS: Build level graph.
        level = {node: -1 for node in residual}
        level[source] = 0
        queue = deque([source])

        while queue:
            u = queue.popleft()

            for v, capacity in residual[u].items():
                if capacity > eps and level[v] == -1:
                    level[v] = level[u] + 1
                    queue.append(v)

        if level[sink] == -1:
            break

        # DFS: Find augmenting paths in the level graph.
        iter_idx = {node: 0 for node in residual}
        nodes = list(residual)
        neighbors = {u: list(residual[u]) for u in nodes}

        def dfs(u, flow):
            if u == sink:
                return flow

            while iter_idx[u] < len(neighbors[u]):
                v = neighbors[u][iter_idx[u]]

                if (residual[u][v] > eps and
                        level[v] == level[u] + 1):
                    pushed = dfs(v, min(flow, residual[u][v]))

                    if pushed > eps:
                        residual[u][v] -= pushed
                        residual[v][u] += pushed
                        return pushed

                iter_idx[u] += 1

            return 0.0

        # Send blocking flow.
        while True:
            pushed = dfs(source, float('inf'))

            if pushed <= eps:
                break

            max_flow += pushed

    return float(max_flow)
