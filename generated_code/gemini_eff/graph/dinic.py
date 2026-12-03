from collections import deque


def dinic(graph: dict[int, list[tuple[int, int]]], source: int, sink: int) -> int:
    if source == sink or not graph:
        return 0

    # Collect and remap node IDs to dense indices 0..n-1 for fast list indexing in CPython.
    nodes: set[int] = {source, sink}
    for u, edges in graph.items():
        nodes.add(u)
        for v, cap in edges:
            if cap > 0:
                nodes.add(v)

    n = len(nodes)
    node_to_idx = {node: i for i, node in enumerate(nodes)}
    s = node_to_idx[source]
    t = node_to_idx[sink]

    # Flat residual edge arrays:
    # Edge i and its reverse edge (i ^ 1) are stored as pairs.
    # For edge i: to[i] = destination, cap[i] = remaining capacity, nxt[i] = next edge index from u.
    head = [-1] * n
    to: list[int] = []
    cap: list[int] = []
    nxt: list[int] = []
    append_to = to.append
    append_cap = cap.append
    append_nxt = nxt.append

    def add_edge(u: int, v: int, c: int) -> None:
        idx = len(to)
        append_to(v)
        append_cap(c)
        append_nxt(head[u])
        head[u] = idx

        append_to(u)
        append_cap(0)
        append_nxt(head[v])
        head[v] = idx + 1

    for u, edges in graph.items():
        ui = node_to_idx[u]
        for v, c in edges:
            if c > 0:
                vi = node_to_idx[v]
                if ui != vi:
                    add_edge(ui, vi, c)

    if head[s] == -1 or head[t] == -1:
        return 0

    INF = 1 << 62
    total_flow = 0
    level = [-1] * n
    ptr = [0] * n
    queue: deque[int] = deque()

    while True:
        # 1. BFS to build level graph from source
        for i in range(n):
            level[i] = -1
        level[s] = 0
        queue.clear()
        queue.append(s)

        q_popleft = queue.popleft
        q_append = queue.append

        while queue:
            u = q_popleft()
            lu = level[u] + 1
            e = head[u]
            while e != -1:
                if cap[e] > 0:
                    v = to[e]
                    if level[v] == -1:
                        level[v] = lu
                        if v == t:
                            # Early exit once sink's level is reached
                            queue.clear()
                            break
                        q_append(v)
                e = nxt[e]

        if level[t] == -1:
            break

        # 2. DFS with current-arc optimization to push blocking flow
        ptr[:] = head

        def dfs(u: int, pushed: int) -> int:
            if u == t or pushed == 0:
                return pushed
            lu = level[u]
            e = ptr[u]
            while e != -1:
                v = to[e]
                c = cap[e]
                if c > 0 and level[v] == lu + 1:
                    tr = dfs(v, pushed if pushed < c else c)
                    if tr > 0:
                        cap[e] -= tr
                        cap[e ^ 1] += tr
                        return tr
                e = nxt[e]
                ptr[u] = e
            level[u] = -1  # Dead-end pruning: mark node as unusable in current phase
            return 0

        while True:
            pushed = dfs(s, INF)
            if pushed == 0:
                break
            total_flow += pushed

    return total_flow
