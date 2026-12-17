import os
import sys

sys.setrecursionlimit(10000)

# Tables over every domain mask (values 1..8 as bits 0..7).
VALS = [tuple(v + 1 for v in range(8) if m >> v & 1) for m in range(256)]
POP = [m.bit_count() for m in range(256)]
MN = [(m & -m).bit_length() if m else 0 for m in range(256)]
MX = [m.bit_length() for m in range(256)]


_STRUCT = {}


def _struct(n):
    got = _STRUCT.get(n)
    if got is None:
        nn = n * n
        peers = []
        units_of = []
        for i in range(nn):
            r, c = divmod(i, n)
            peers.append(tuple([r * n + k for k in range(n) if k != c] +
                               [k * n + c for k in range(n) if k != r]))
            units_of.append((r, n + c))
        units = ([tuple(r * n + k for k in range(n)) for r in range(n)] +
                 [tuple(k * n + c for k in range(n)) for c in range(n)])
        gt_keep = [~((1 << v) - 1) for v in range(n + 2)]  # values > v
        lt_keep = [(1 << (v - 1)) - 1 if v else 0
                   for v in range(n + 2)]  # values < v
        got = (peers, units_of, units, gt_keep, lt_keep)
        _STRUCT[n] = got
    return got


def solve_puzzle(n, givens, ineqs):
    nn = n * n
    full = (1 << n) - 1
    peers, units_of, units, gt_keep, lt_keep = _struct(n)
    gt = [[] for _ in range(nn)]   # gt[i]: cells that must exceed i
    lt = [[] for _ in range(nn)]   # lt[i]: cells that must be below i
    for a, b in ineqs:
        gt[a].append(b)
        lt[b].append(a)
    deg = [len(gt[i]) + len(lt[i]) for i in range(nn)]

    def shrink(dom, i, new, q, inq, dirty):
        if new == 0:
            return False
        old = dom[i]
        dom[i] = new
        flags, dlist = dirty
        for u in units_of[i]:
            if not flags[u]:
                flags[u] = 1
                dlist.append(u)
        if not inq[i] and ((new & (new - 1)) == 0
                           or MN[old] != MN[new] or MX[old] != MX[new]):
            inq[i] = 1
            q.append(i)
        return True

    def propagate(dom, q, inq, dirty):
        while q:
            i = q.pop()
            inq[i] = 0
            m = dom[i]
            if m & (m - 1) == 0:  # singleton: leave row and column
                for p in peers[i]:
                    if dom[p] & m:
                        if not shrink(dom, p, dom[p] & ~m, q, inq, dirty):
                            return False
            if gt[i]:
                keep = gt_keep[MN[m]]
                for j in gt[i]:
                    if dom[j] & ~keep:
                        if not shrink(dom, j, dom[j] & keep, q, inq, dirty):
                            return False
            if lt[i]:
                keep = lt_keep[MX[m]]
                for j in lt[i]:
                    if dom[j] & ~keep:
                        if not shrink(dom, j, dom[j] & keep, q, inq, dirty):
                            return False
        return True

    def hidden_singles(dom, dirty, q, inq):
        """Assign values fitting in one cell of a dirty row/column.
        Returns (found, new_dirty), or None on contradiction."""
        found = False
        new_dirty = [bytearray(2 * n), []]
        for ui in dirty[1]:
            unit = units[ui]
            cnt = [0] * (n + 1)
            last = [0] * (n + 1)
            singles = 0
            for i in unit:
                m = dom[i]
                if m & (m - 1) == 0:
                    singles |= m
                else:
                    for v in VALS[m]:
                        cnt[v] += 1
                        last[v] = i
            if POP[singles] == n:
                continue
            for v in VALS[full & ~singles]:
                if cnt[v] == 0:
                    return None
                if cnt[v] == 1:
                    i = last[v]
                    if not shrink(dom, i, 1 << (v - 1), q, inq, new_dirty):
                        return None
                    found = True
        return found, new_dirty

    def search(dom, q, dirty):
        inq = bytearray(nn)
        for i in q:
            inq[i] = 1
        while True:
            if not propagate(dom, q, inq, dirty):
                return None
            res = hidden_singles(dom, dirty, q, inq)
            if res is None:
                return None
            found, dirty = res
            if not found:
                break
        # Branch on the cell with fewest values (ties: most inequalities).
        best = -1
        best_key = 999
        for i in range(nn):
            m = dom[i]
            if m & (m - 1):
                key = POP[m] * 32 - deg[i]
                if key < best_key:
                    best_key = key
                    best = i
        if best < 0:
            return dom
        m = dom[best]
        u = units_of[best]
        # Try values in the direction the inequalities lean: a cell that
        # must sit below several others is likelier small, one that must
        # sit above several others likelier large, so the first branch
        # is the one propagation is least likely to refute.
        bits = []
        while m:
            b = m & -m
            m ^= b
            bits.append(b)
        if len(lt[best]) > len(gt[best]):
            bits.reverse()
        for b in bits:
            child = dom[:]
            child[best] = b
            flags = bytearray(2 * n)
            flags[u[0]] = flags[u[1]] = 1
            got = search(child, [best], [flags, [u[0], u[1]]])
            if got is not None:
                return got
        return None

    # Inequality-chain bounds: a cell sitting above a chain of L smaller
    # cells cannot take a value <= L, and one below a chain of U larger
    # cells cannot take a value > n - U. Relax both depths to a fixpoint
    # (chains are short, so a few passes settle them) and trim the
    # starting domains before search ever branches.
    below = [0] * nn
    above = [0] * nn
    for _ in range(nn):
        moved = False
        for i in range(nn):
            for a in lt[i]:
                if below[a] + 1 > below[i]:
                    below[i] = below[a] + 1
                    moved = True
            for b in gt[i]:
                if above[b] + 1 > above[i]:
                    above[i] = above[b] + 1
                    moved = True
        if not moved:
            break
    dom = [full & ~((1 << below[i]) - 1) & ((1 << (n - above[i])) - 1)
           for i in range(nn)]
    for i, g in enumerate(givens):
        if g:
            dom[i] &= 1 << (g - 1)
    # Only trimmed cells can move a neighbour: a full domain's bounds
    # (above 1, below n) are already baked into the chain trimming, and
    # it is not a singleton, so queueing it would be a no-op pass.
    queue = [i for i in range(nn) if dom[i] != full]
    sol = search(dom, queue, [bytearray([1]) * (2 * n), list(range(2 * n))])
    return [m.bit_length() for m in sol]


def solve_batch(data):
    nums = list(map(int, data.split()))
    if not nums:
        return ""
    pos = 1
    out = []
    for _ in range(nums[0]):
        n, k = nums[pos], nums[pos + 1]
        pos += 2
        givens = nums[pos:pos + n * n]
        pos += n * n
        ineqs = []
        for _ in range(k):
            r1, c1, r2, c2 = nums[pos:pos + 4]
            pos += 4
            ineqs.append((r1 * n + c1, r2 * n + c2))
        sol = solve_puzzle(n, givens, ineqs)
        for r in range(n):
            out.append(" ".join(map(str, sol[r * n:(r + 1) * n])))
    return "\n".join(out) + "\n"


def main():
    in_dir = os.environ.get("MAKEFUN_INPUT_DIR", "/input")
    out_dir = os.environ.get("MAKEFUN_OUTPUT_DIR", "/output")
    names = []
    if os.path.isdir(in_dir):
        names = sorted(f for f in os.listdir(in_dir) if f.endswith(".in"))
    if not names:
        sys.stdout.write(solve_batch(sys.stdin.buffer.read()))
        return
    os.makedirs(out_dir, exist_ok=True)
    for name in names:
        with open(os.path.join(in_dir, name), "rb") as fh:
            answer = solve_batch(fh.read())
        with open(os.path.join(out_dir, name[:-3] + ".out"), "w") as fh:
            fh.write(answer)


if __name__ == "__main__":
    main()
