"""64-Maze Blitz: fastest Python solver for batches of 2D grid mazes.

Reads one batch from <input>/<id>.in and writes one answer per line to
<output>/<id>.out (the grader mounts exactly one .in file under /input and
reads the matching .out file under /output; stdin/stdout are not used in
grading). The directories come from MAKEFUN_INPUT_DIR / MAKEFUN_OUTPUT_DIR
when the harness sets them (the process driver points them at host
directories; a containerized driver sets them to /input and /output), and
fall back to /input and /output otherwise. When no input directory holds a
test file, it falls back to stdin/stdout so the public sample can be checked
locally with `python3 main.py < sample.txt`.

Input: line 1 is T (1..64). Each maze: a line "R C" (2<=R,C<=120) followed
by R lines of C chars: '.' open, '#' wall, 'S' start, 'E' exit.
Output: per maze, the fewest 4-directional steps from 'S' to 'E', or -1.

Algorithm: lockstep bidirectional BFS over a flat grid padded with a
one-cell wall border (so neighbours never leave the grid and no bounds
checks are needed in the hot loop).
  - Rows are converted with bytes.translate (C speed) and copied into a
    padded bytearray: 0 = open, 1 = wall, 2 = visited from S, 3 = visited
    from E. 'S'/'E' are located with bytes.find (C speed).
  - Visited cells are marked in place in the same bytearray, so there is
    no separate visited/dist set; a parallel int list `dep` records the
    depth at which each cell was first reached, which is what makes the
    meeting distance exact.
  - Both frontiers expand one level per round, S first, then E. The first
    meeting found is the shortest path: a path of length L is first met in
    round floor((L-1)/2), and inside a round the S expansion only meets
    paths of length <= 2r+1 while the E expansion can also meet 2r+2, so
    expanding S first returns the minimum. (A smaller-frontier order or a
    "current depth" guess for the met cell would both be wrong in general.)
  - If a side's frontier empties with no meeting, 'E' is unreachable: -1.
    An unreachable 'E' sealed in a tiny pocket costs almost nothing,
    because the E side exhausts in a level or two.
"""

import os
import sys

TAB = bytes.maketrans(b".#SE", b"\x00\x01\x00\x00")


def solve(data):
    toks = data.split()
    t = int(toks[0])
    i = 1
    ans = []
    for _ in range(t):
        R = int(toks[i])
        C = int(toks[i + 1])
        i += 2
        W = C + 2
        size = (R + 2) * W
        grid = bytearray(b"\x01") * size
        dep = [0] * size
        base = W + 1
        s = e = -1
        for r in range(R):
            row = toks[i]
            i += 1
            off = base + r * W
            grid[off:off + C] = row.translate(TAB)
            j = row.find(83)  # 'S'
            if j >= 0:
                s = off + j
            j = row.find(69)  # 'E'
            if j >= 0:
                e = off + j
        if s == e:
            ans.append(0)
            continue
        grid[s] = 2
        dep[s] = 0
        grid[e] = 3
        dep[e] = 0
        curS = [s]
        curE = [e]
        dS = 0
        dE = 0
        found = -1
        while curS and curE:
            # Expand one S level (depth dS -> dS + 1).
            nxt = []
            ap = nxt.append
            nd = dS + 1
            for u in curS:
                v = u - 1
                g = grid[v]
                if not g:
                    grid[v] = 2
                    dep[v] = nd
                    ap(v)
                elif g == 3:
                    found = nd + dep[v]
                    break
                v = u + 1
                g = grid[v]
                if not g:
                    grid[v] = 2
                    dep[v] = nd
                    ap(v)
                elif g == 3:
                    found = nd + dep[v]
                    break
                v = u - W
                g = grid[v]
                if not g:
                    grid[v] = 2
                    dep[v] = nd
                    ap(v)
                elif g == 3:
                    found = nd + dep[v]
                    break
                v = u + W
                g = grid[v]
                if not g:
                    grid[v] = 2
                    dep[v] = nd
                    ap(v)
                elif g == 3:
                    found = nd + dep[v]
                    break
            if found >= 0:
                break
            curS = nxt
            if not curS:
                break
            dS = nd
            # Expand one E level (depth dE -> dE + 1).
            nxt = []
            ap = nxt.append
            nd = dE + 1
            for u in curE:
                v = u - 1
                g = grid[v]
                if not g:
                    grid[v] = 3
                    dep[v] = nd
                    ap(v)
                elif g == 2:
                    found = nd + dep[v]
                    break
                v = u + 1
                g = grid[v]
                if not g:
                    grid[v] = 3
                    dep[v] = nd
                    ap(v)
                elif g == 2:
                    found = nd + dep[v]
                    break
                v = u - W
                g = grid[v]
                if not g:
                    grid[v] = 3
                    dep[v] = nd
                    ap(v)
                elif g == 2:
                    found = nd + dep[v]
                    break
                v = u + W
                g = grid[v]
                if not g:
                    grid[v] = 3
                    dep[v] = nd
                    ap(v)
                elif g == 2:
                    found = nd + dep[v]
                    break
            if found >= 0:
                break
            curE = nxt
            if not curE:
                break
            dE = nd
        ans.append(found)
    return ans


def main():
    in_dir = os.environ.get("MAKEFUN_INPUT_DIR", "/input")
    out_dir = os.environ.get("MAKEFUN_OUTPUT_DIR", "/output")
    names = []
    if os.path.isdir(in_dir):
        names = sorted(n for n in os.listdir(in_dir) if n.endswith(".in"))
    if names:
        name = names[0]
        with open(os.path.join(in_dir, name), "rb") as f:
            data = f.read()
        ans = solve(data)
        os.makedirs(out_dir, exist_ok=True)
        with open(os.path.join(out_dir, name[:-3] + ".out"), "w") as f:
            f.write("\n".join(map(str, ans)) + "\n")
    else:
        data = sys.stdin.buffer.read()
        ans = solve(data)
        sys.stdout.write("\n".join(map(str, ans)) + "\n")


if __name__ == "__main__":
    main()
