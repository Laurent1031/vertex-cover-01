"""Exact minimum vertex cover size for a batch of graphs (N <= 40).

Reads the only file in /input, writes one integer per graph to
/output/<id>.out. Three exact routes, chosen per graph:

- Bipartite graphs (trees and forests included): Koenig's theorem,
  minimum cover = maximum matching, found with Kuhn's algorithm
  after a bitmask two-colouring. This is polynomial where plain
  branching explodes (dense bipartite graphs).
- Dense non-bipartite graphs: minimum cover = N - maximum
  independent set = N - maximum clique of the complement, solved
  with Tomita-style branch and bound with greedy colouring bounds;
  the complement is sparse exactly when the graph is dense.
- Everything else: maximum independent set on Python-int bitmasks
  with isolated-vertex and leaf reductions (a leaf is always in
  some maximum independent set, so take it and drop it with its
  neighbour), connected-component splitting, memoisation on the
  vertex mask, and branching on a maximum-degree vertex.

Duplicate edges and isolated vertices are handled by construction:
adjacency is a bitmask per vertex, so a repeated edge sets the same
bit twice and an isolated vertex simply never constrains the cover.
"""
import os
import sys

sys.setrecursionlimit(10000)


def bipartite_cover(n, adj):
    """Minimum cover size if the graph is bipartite, else None."""
    color = [-1] * n
    for s in range(n):
        if color[s] != -1:
            continue
        color[s] = 0
        stack = [s]
        while stack:
            v = stack.pop()
            nb = adj[v]
            cv = color[v]
            while nb:
                lsb = nb & -nb
                u = lsb.bit_length() - 1
                nb ^= lsb
                if color[u] == -1:
                    color[u] = cv ^ 1
                    stack.append(u)
                elif color[u] == cv:
                    return None
    # Kuhn's algorithm from the colour-0 side, low degree first.
    left = []
    for v in range(n):
        if color[v] == 0 and adj[v]:
            lst = []
            nb = adj[v]
            while nb:
                lsb = nb & -nb
                lst.append(lsb.bit_length() - 1)
                nb ^= lsb
            left.append(lst)
    left.sort(key=len)
    match_r = [-1] * n
    seen = [0] * n
    stamp = 0

    def try_k(u):
        for w in left[u]:
            if seen[w] == stamp:
                continue
            seen[w] = stamp
            if match_r[w] == -1 or try_k(match_r[w]):
                match_r[w] = u
                return True
        return False

    matching = 0
    for u in range(len(left)):
        stamp += 1
        if try_k(u):
            matching += 1
    return matching


def mis(adj, mask, memo):
    """Size of a maximum independent set inside vertex bitmask `mask`."""
    m = mask
    add = 0
    # Reductions until none applies: isolated vertices are all taken;
    # a leaf is taken and removed together with its only neighbour.
    changed = True
    while changed and m:
        changed = False
        rest = m
        while rest:
            lsb = rest & -rest
            v = lsb.bit_length() - 1
            rest ^= lsb
            if not (m >> v) & 1:
                continue
            nb = adj[v] & m
            if not nb:
                add += 1
                m ^= lsb
                changed = True
            elif nb & (nb - 1) == 0:
                add += 1
                m &= ~(lsb | nb)
                changed = True
    if not m:
        return add
    hit = memo.get(m)
    if hit is not None:
        return add + hit
    # Split into connected components; solve each on its own.
    seed = m & -m
    comp = seed
    frontier = seed
    while frontier:
        nxt = 0
        f = frontier
        while f:
            lsb = f & -f
            nxt |= adj[lsb.bit_length() - 1]
            f ^= lsb
        frontier = nxt & m & ~comp
        comp |= frontier
    if comp != m:
        total = mis(adj, comp, memo) + mis(adj, m ^ comp, memo)
        memo[m] = total
        return add + total
    # Branch on a maximum-degree vertex: exclude it, or take it and
    # drop its closed neighbourhood.
    best_v = -1
    best_d = -1
    rest = m
    while rest:
        lsb = rest & -rest
        v = lsb.bit_length() - 1
        rest ^= lsb
        d = (adj[v] & m).bit_count()
        if d > best_d:
            best_d = d
            best_v = v
    bit = 1 << best_v
    exclude = mis(adj, m ^ bit, memo)
    take = 1 + mis(adj, m & ~(adj[best_v] | bit), memo)
    total = exclude if exclude > take else take
    memo[m] = total
    return add + total


def max_clique_size(n, cadj):
    """Tomita MCQ: maximum clique size, cadj = neighbour bitmasks."""
    best = 0

    def color_sort(p):
        order = []
        bounds = []
        color = 0
        while p:
            color += 1
            avail = p[:]
            while avail:
                v = avail.pop()
                order.append(v)
                bounds.append(color)
                p.remove(v)
                avail = [u for u in avail if not (cadj[v] >> u) & 1]
        return order, bounds

    def expand(r, p):
        nonlocal best
        order, bounds = color_sort(p)
        for i in range(len(order) - 1, -1, -1):
            if r + bounds[i] <= best:
                return
            v = order[i]
            new_p = [u for u in order[:i] if (cadj[v] >> u) & 1]
            if new_p:
                expand(r + 1, new_p)
            elif r + 1 > best:
                best = r + 1

    expand(0, list(range(n)))
    return best


def cover(n, adj):
    edges2 = 0
    for a in adj:
        edges2 += a.bit_count()
    if edges2 == 0:
        return 0
    bc = bipartite_cover(n, adj)
    if bc is not None:
        return bc
    if n > 1 and edges2 > 0.45 * n * (n - 1):
        full = (1 << n) - 1
        cadj = [full ^ adj[v] ^ (1 << v) for v in range(n)]
        return n - max_clique_size(n, cadj)
    return n - mis(adj, (1 << n) - 1, {})


def solve(data):
    nums = list(map(int, data.split()))
    if not nums:
        return ""
    t = nums[0]
    i = 1
    out = []
    for _ in range(t):
        n = nums[i]
        m = nums[i + 1]
        i += 2
        adj = [0] * n
        for _ in range(m):
            u = nums[i]
            v = nums[i + 1]
            i += 2
            adj[u] |= 1 << v
            adj[v] |= 1 << u
        out.append(str(cover(n, adj)))
    return "\n".join(out) + "\n"


def main():
    try:
        names = os.listdir("/input")
    except OSError:
        names = []
    if names:
        name = names[0]
        with open("/input/" + name, "rb") as f:
            data = f.read()
        os.makedirs("/output", exist_ok=True)
        out_name = name[:-3] + ".out" if name.endswith(".in") else name + ".out"
        with open("/output/" + out_name, "w") as f:
            f.write(solve(data))
    else:
        sys.stdout.write(solve(sys.stdin.buffer.read()))


if __name__ == "__main__":
    main()
