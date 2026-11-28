from collections import deque
from typing import Dict, List, Tuple


def dinic(
    graph: Dict[int, List[Tuple[int, float]]],
    source: int,
    sink: int,
) -> float:
    """Computes the maximum flow from source to sink using Dinic's algorithm."""
    if source == sink:
        return 0.0

    # Collect all vertices (including nodes that only appear as destinations)
    nodes = set(graph.keys())
    for neighbors in graph.values():
        for v, _ in neighbors:
            nodes.add(v)

    if source not in nodes or sink not in nodes:
        return 0.0

    # Residual graph: adj[u] stores lists of [to, capacity, reverse_edge_index]
    adj: Dict[int, List[List]] = {u: [] for u in nodes}

    for u, neighbors in graph.items():
        for v, cap in neighbors:
            if cap <= 0:
                continue
            fwd_idx = len(adj[u])
            rev_idx = len(adj[v])
            adj[u].append([v, float(cap), rev_idx])
            adj[v].append([u, 0.0, fwd_idx])

    level: Dict[int, int] = {}

    def bfs() -> bool:
        """Builds the level graph and returns True if sink is reachable."""
        level.clear()
        level[source] = 0
        queue = deque([source])

        while queue:
            u = queue.popleft()
            for v, cap, _ in adj[u]:
                if cap > 1e-12 and v not in level:
                    level[v] = level[u] + 1
                    queue.append(v)

        return sink in level

    def dfs(u: int, pushed: float, ptr: Dict[int, int]) -> float:
        """Pushes blocking flow along shortest paths in the level graph."""
        if pushed <= 1e-12 or u == sink:
            return pushed

        edges = adj[u]
        while ptr[u] < len(edges):
            edge = edges[ptr[u]]
            v, cap, rev_idx = edge[0], edge[1], edge[2]

            if level.get(v) == level[u] + 1 and cap > 1e-12:
                flow = dfs(v, min(pushed, cap), ptr)
                if flow > 1e-12:
                    edge[1] -= flow
                    adj[v][rev_idx][1] += flow
                    return flow

            ptr[u] += 1

        return 0.0

    max_flow = 0.0
    while bfs():
        ptr = {u: 0 for u in nodes}
        while True:
            pushed = dfs(source, float("inf"), ptr)
            if pushed <= 1e-12:
                break
            max_flow += pushed

    return float(max_flow)
