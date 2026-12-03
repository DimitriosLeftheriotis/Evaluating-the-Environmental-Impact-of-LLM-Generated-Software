from collections import deque


def dinic(graph, source, sink):
    """
    Compute the maximum flow from `source` to `sink` using Dinic's algorithm.

    Parameters
    ----------
    graph : dict[int, list[tuple[int, int]]]
        Adjacency list. graph[u] is a list of (v, capacity) pairs meaning
        there is a directed edge u -> v with the given capacity.
    source : int
    sink : int

    Returns
    -------
    int
        The maximum flow from `source` to `sink`.

    Notes on the implementation
    ----------------------------
    - Nodes are remapped to a dense 0..n-1 index space so all hot-path
      data structures are plain Python lists (fast attribute-free access)
      rather than dicts.
    - Edges are stored as flat parallel lists (`to_node`, `edge_cap`) with
      each edge's reverse edge at the paired index (eid ^ 1), the classic
      "even forward / odd backward" trick, avoiding any per-edge object
      overhead.
    - The level graph is built with a single BFS per phase using a deque.
    - The blocking flow for each phase is found with a single iterative
      DFS (no recursion, so no Python recursion-limit/overhead concerns)
      that keeps a persistent "current arc" pointer (`it`) per node so
      each edge is scanned at most once per phase - this is exactly
      Dinic's O(V^2 * E) current-arc optimization, done without the
      overhead of Python function calls per DFS step.
    """
    if source == sink:
        return 0

    # ---- Build a compact 0..n-1 index space for all referenced nodes ----
    nodes = set(graph.keys())
    for edges in graph.values():
        for v, _ in edges:
            nodes.add(v)
    nodes.add(source)
    nodes.add(sink)

    index = {node: i for i, node in enumerate(nodes)}
    n = len(index)
    s = index[source]
    t = index[sink]

    # ---- Build edge-list graph representation ----
    # graph_adj[u] = list of edge ids outgoing from u
    # to_node[eid]  = destination of edge eid
    # edge_cap[eid] = residual capacity of edge eid
    # The reverse of edge eid is always eid ^ 1 (edges are added in pairs).
    graph_adj = [[] for _ in range(n)]
    to_node = []
    edge_cap = []
    to_append = to_node.append
    cap_append = edge_cap.append

    for u, edges in graph.items():
        ui = index[u]
        adj_u = graph_adj[ui]
        for v, c in edges:
            vi = index[v]
            eid = len(to_node)
            adj_u.append(eid)
            to_append(vi)
            cap_append(c)
            graph_adj[vi].append(eid + 1)
            to_append(ui)
            cap_append(0)

    if not graph_adj[s]:
        return 0

    max_flow = 0

    while True:
        # ---------------- BFS: build the level graph ----------------
        level = [-1] * n
        level[s] = 0
        q = deque((s,))
        q_append = q.append
        q_popleft = q.popleft
        while q:
            u = q_popleft()
            lu_next = level[u] + 1
            for eid in graph_adj[u]:
                if edge_cap[eid] > 0:
                    v = to_node[eid]
                    if level[v] < 0:
                        level[v] = lu_next
                        q_append(v)

        if level[t] < 0:
            break  # sink unreachable -> no more augmenting flow possible

        # ------- Blocking flow: iterative DFS with current-arc opt -------
        it = [0] * n
        stack = [s]
        edge_stack = []
        stack_append = stack.append
        stack_pop = stack.pop
        edge_append = edge_stack.append
        edge_pop = edge_stack.pop

        while stack:
            u = stack[-1]

            if u == t:
                # Find the bottleneck edge: the one with minimum residual
                # capacity along the path. We must cut the path at the
                # EARLIEST (closest to source) such edge, since everything
                # discovered beyond it was only reached through that now-
                # saturated arc and is no longer valid for this phase.
                bottleneck = edge_cap[edge_stack[0]]
                cut = 0
                for idx in range(1, len(edge_stack)):
                    c = edge_cap[edge_stack[idx]]
                    if c < bottleneck:
                        bottleneck = c
                        cut = idx
                for e in edge_stack:
                    edge_cap[e] -= bottleneck
                    edge_cap[e ^ 1] += bottleneck
                max_flow += bottleneck
                del stack[cut + 1:]
                del edge_stack[cut:]
                continue

            adj_u = graph_adj[u]
            len_adj = len(adj_u)
            iu = it[u]
            level_next = level[u] + 1
            pushed = False
            while iu < len_adj:
                eid = adj_u[iu]
                if edge_cap[eid] > 0 and level[to_node[eid]] == level_next:
                    it[u] = iu
                    stack_append(to_node[eid])
                    edge_append(eid)
                    pushed = True
                    break
                iu += 1

            if not pushed:
                it[u] = iu
                level[u] = -1  # dead end for this phase
                stack_pop()
                if edge_stack:
                    edge_pop()

    return max_flow
