def dinic(graph, source, sink):
    if source == sink:
        return 0

    # Compress node identifiers into contiguous integer indices.
    nodes = list(graph)
    present = set(nodes)

    for edges in graph.values():
        for v, _ in edges:
            if v not in present:
                present.add(v)
                nodes.append(v)

    n = len(nodes)
    index = {v: i for i, v in enumerate(nodes)}

    if source not in index or sink not in index:
        return 0

    s = index[source]
    t = index[sink]

    # Residual graph: [destination, residual_capacity, reverse_index].
    adj = [[] for _ in range(n)]

    for u, edges in graph.items():
        ui = index[u]
        au = adj[ui]

        for v, cap in edges:
            if cap <= 0:
                continue

            vi = index[v]
            av = adj[vi]

            fi = len(au)
            ri = len(av)

            if ui == vi:
                au.append([vi, cap, fi + 1])
                au.append([ui, 0, fi])
            else:
                au.append([vi, cap, ri])
                av.append([ui, 0, fi])

    level = [-1] * n
    it = [0] * n
    queue = [0] * n

    total = 0

    while True:
        # BFS: construct the level graph.
        for i in range(n):
            level[i] = -1

        level[s] = 0
        queue[0] = s
        head = 0
        tail = 1

        while head < tail:
            u = queue[head]
            head += 1
            next_level = level[u] + 1

            for e in adj[u]:
                v, cap, _ = e
                if cap > 0 and level[v] < 0:
                    level[v] = next_level
                    queue[tail] = v
                    tail += 1

        if level[t] < 0:
            break

        # Reset current-arc pointers.
        for i in range(n):
            it[i] = 0

        # Iterative DFS to find augmenting paths in the level graph.
        path_nodes = [s]
        path_edges = []
        path_caps = []

        while path_nodes:
            u = path_nodes[-1]

            if u == t:
                flow = path_caps[-1]

                # Augment along the entire path.
                for j, (pu, ei) in enumerate(path_edges):
                    e = adj[pu][ei]
                    e[1] -= flow
                    adj[e[0]][e[2]][1] += flow

                total += flow

                # Backtrack to the earliest saturated edge.
                while path_edges:
                    pu, ei = path_edges[-1]
                    if adj[pu][ei][1] == 0:
                        break
                    path_edges.pop()
                    path_nodes.pop()

                if not path_edges:
                    path_nodes[:] = [s]
                    path_caps.clear()
                else:
                    # Remove the saturated edge and everything after it.
                    path_edges.pop()
                    path_nodes.pop()
                    path_caps.pop()

                continue

            au = adj[u]
            i = it[u]

            # Advance past unusable edges.
            while i < len(au):
                e = au[i]
                if e[1] > 0 and level[e[0]] == level[u] + 1:
                    break
                i += 1

            it[u] = i

            if i == len(au):
                # Dead end: prune this vertex for this BFS phase.
                level[u] = -1
                path_nodes.pop()

                if path_edges:
                    path_edges.pop()
                    path_caps.pop()

                    if path_nodes:
                        it[path_nodes[-1]] += 1
                continue

            e = au[i]
            v = e[0]
            cap = e[1]

            path_edges.append((u, i))
            path_nodes.append(v)
            path_caps.append(
                cap if not path_caps else min(path_caps[-1], cap)
            )

    return total
