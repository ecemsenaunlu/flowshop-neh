
from dataclasses import dataclass
from typing import Dict, List, Tuple, Optional
import re, time, urllib.request

urllib.request.urlretrieve(
    "https://people.brunel.ac.uk/~mastjjb/jeb/orlib/files/flowshop1.txt",
    "flowshop.txt"
)

@dataclass
class FlowshopInstance:
    name: str
    n_jobs: int
    n_machines: int
    p: List[List[int]]

def _is_two_ints_line(line: str) -> bool:
    parts = line.strip().split()
    return len(parts) == 2 and all(re.fullmatch(r"-?\d+", x) for x in parts)

def load_orlib_flowshop1(path: str):
    with open(path, "r", encoding="utf-8", errors="ignore") as f:
        raw = [ln.rstrip("\n") for ln in f]
    lines = [ln.strip() for ln in raw]
    inst = {}
    i = 0; idx = 0
    while i < len(lines):
        if not lines[i]: i += 1; continue
        header = lines[i]; i += 1
        while i < len(lines) and not lines[i]: i += 1
        if i >= len(lines) or not _is_two_ints_line(lines[i]): continue
        n, m = map(int, lines[i].split()); i += 1
        p = [[0]*m for _ in range(n)]
        for j in range(n):
            while i < len(lines) and not lines[i]: i += 1
            row = list(map(int, lines[i].split()))
            for t in range(0, 2*m, 2):
                mach = row[t]; pr = row[t+1]
                if 1 <= mach <= m and (0 not in row[0:2*m:2]): mach -= 1
                p[j][mach] = pr
            i += 1
        idx += 1
        name = re.sub(r"[^A-Za-z0-9]+", "", header.split()[0])
        if not name: name = f"inst{idx:02d}"
        inst[name] = FlowshopInstance(name, n, m, p)
    return inst

def makespan(o, p):
    m = len(p[0]); C = [0]*m
    for j in o:
        C[0] += p[j][0]
        for k in range(1, m):
            C[k] = max(C[k], C[k-1]) + p[j][k]
    return C[-1]

def neh(p):
    n = len(p)
    jobs = sorted(range(n), key=lambda j: sum(p[j]), reverse=True)
    s = [jobs[0]]; bc = makespan(s, p)
    for j in jobs[1:]:
        best = None
        for pos in range(len(s)+1):
            c = s[:pos] + [j] + s[pos:]
            cmax = makespan(c, p)
            if best is None or cmax < best[0]:
                best = (cmax, c)
        s = best[1]; bc = best[0]
    return s, bc

if __name__ == "__main__":
    r = load_orlib_flowshop1("flowshop.txt")
    first = list(r.keys())[0]
    seq, c = neh(r[first].p)
    print("Instance:", first)
    print("Cmax:", c)
