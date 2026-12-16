"""Exact minimum vertex cover size for a batch of graphs (N <= 40).

Reads the only file in /input, writes one integer per graph to
/output/<id>.out. Minimum cover = N - maximum independent set.
The independent set is solved exactly on Python-int bitmasks with
isolated-vertex stripping, connected-component splitting, memoisation
on the vertex mask, and branching on a maximum-degree vertex
(exclude it, or take it and drop its closed neighbourhood).
Duplicate edges and isolated vertices are handled by construction.
"""
import os
import sys


def mis(adj, mask, memo):
    """Size of a maximum independent set inside vertex bitmask `mask`."""
    # Strip isolated vertices: they are all in some maximum set.
    m = mask
    iso = 0
    rest = m
    while rest:
        lsb = rest & -rest
        v = lsb.bit_length() - 1
        rest ^= lsb
        if not (adj[v] & m):
            iso += 1
            m ^= lsb
    if not m:
        return iso
    hit = memo.get(m)
    if hit is not None:
        return iso + hit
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
        return iso + total
    # Branch on a maximum-degree vertex.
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
    return iso + total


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
        full = (1 << n) - 1
        out.append(str(n - mis(adj, full, {})))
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
