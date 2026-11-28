from collections import deque, defaultdict

def dinic(graph, source, sink):
    """
    Compute the maximum flow from `source` to `sink` using Dinic's algorithm.

    Parameters:
        graph: dict of int -> list of tuples (neighbor, capacity)
        source: int, the source node
        sink: int, the sink node

    Returns:
        float: the maximum flow value from source to sink
    """
    # Build adjacency structure with residual edges.
    # adj[u] is a list of edges, each edge is [to, capacity, index_of_reverse_edge]
    adj = defaultdict(list)

    # Collect all nodes that appear anywhere (as source, as destination, or isolated keys)
    nodes = set(graph.keys())
    for u, edges in graph.items():
        for v, cap in edges:
            nodes.add(v)
    nodes.add(source)
    nodes.add(sink)

    # Ensure every node has an entry in adj (even if empty)
    for n in nodes:
        _ = adj[n]

    def add_edge(u, v, cap):
        # forward edge
        adj[u].append([v, cap, len(adj[v])])
        # reverse edge with 0 capacity
        adj[v].append([u, 0.0, len(adj[u]) - 1])

    for u, edges in graph.items():
        for v, cap in edges:
            add_edge(u, v, float(cap))

    def bfs_level_graph():
        level = {n: -1 for n in adj}
        level[source] = 0
        q = deque([source])
        while q:
            u = q.popleft()
            for edge in adj[u]:
                v, cap, _ = edge
                if cap > 1e-12 and level[v] < 0:
                    level[v] = level[u] + 1
                    q.append(v)
        return level if level[sink] >= 0 else None

    def dfs_blocking_flow(u, pushed, level, it):
        if u == sink:
            return pushed
        while it[u] < len(adj[u]):
            edge = adj[u][it[u]]
            v, cap, rev_index = edge
            if cap > 1e-12 and level[v] == level[u] + 1:
                d = dfs_blocking_flow(v, min(pushed, cap), level, it)
                if d > 1e-12:
                    edge[1] -= d
                    adj[v][rev_index][1] += d
                    return d
            it[u] += 1
        return 0.0

    max_flow = 0.0

    while True:
        level = bfs_level_graph()
        if level is None:
            break
        it = {n: 0 for n in adj}
        while True:
            pushed = dfs_blocking_flow(source, float('inf'), level, it)
            if pushed <= 1e-12:
                break
            max_flow += pushed

    return max_flow
