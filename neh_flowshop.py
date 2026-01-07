from dataclasses import dataclass
from typing import Dict, List, Tuple, Optional
import re, time, urllib.request

# 1) Download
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
    return len(parts) == 2 and all(re.fullmatch(r"\d+", x) for x in parts)

def _extract_instance_name(header: str, idx: int) -> str:
    """
    Try to extract a canonical ORLIB name from header:
      car1..car8, hel1..hel2, reC01..reC41 (varies)
    If not found, return instXX.
    """
    h = header.strip()

    m = re.search(r"\b(car[1-8]|hel[1-2]|reC\d+|rec\d+)\b", h, flags=re.IGNORECASE)
    if m:
        name = m.group(1)

        return name.replace("REC", "reC").replace("Rec", "reC")

    tok = re.sub(r"[^A-Za-z0-9]+", "", h.split()[0]) if h.split() else ""
    return tok if tok else f"inst{idx:02d}"

def load_orlib_flowshop1(path: str) -> Dict[str, FlowshopInstance]:
    with open(path, "r", encoding="utf-8", errors="ignore") as f:
        raw_lines = [ln.rstrip("\n") for ln in f]

    lines = [ln.strip() for ln in raw_lines]

    instances: Dict[str, FlowshopInstance] = {}
    i = 0
    inst_idx = 0

    while i < len(lines):
        if not lines[i]:
            i += 1
            continue

        header = lines[i]
        i += 1

        while i < len(lines) and not lines[i]:
            i += 1
        if i >= len(lines) or not _is_two_ints_line(lines[i]):
            continue

        n, m = map(int, lines[i].split())
        i += 1

        p = [[0] * m for _ in range(n)]
        for job in range(n):
            while i < len(lines) and not lines[i]:
                i += 1
            if i >= len(lines):
                raise ValueError(f"EOF while reading jobs for header: {header}")

            row = list(map(int, lines[i].split()))
            if len(row) < 2 * m:
                raise ValueError(f"Job line too short under '{header}'. Got {len(row)} ints, expected {2*m}.")

            for t in range(0, 2 * m, 2):
                mach = row[t]
                proc = row[t + 1]
      
                if mach >= 1 and mach <= m and (0 not in row[0:2*m:2]):
                    mach -= 1
                p[job][mach] = proc

            i += 1

        inst_idx += 1
        name = _extract_instance_name(header, inst_idx)

     
        base = name
        k = 2
        while name in instances:
            name = f"{base}_{k}"
            k += 1

        instances[name] = FlowshopInstance(name, n, m, p)

    if not instances:
        raise ValueError("No instances parsed. File format mismatch or empty file.")
    return instances

def makespan(order: List[int], p: List[List[int]]) -> int:
    m = len(p[0])
    C = [0] * m
    for j in order:
        C[0] += p[j][0]
        for k in range(1, m):
            C[k] = max(C[k], C[k-1]) + p[j][k]
    return C[-1]

def neh(p: List[List[int]]) -> Tuple[List[int], int]:
    n = len(p)
    jobs = sorted(range(n), key=lambda j: sum(p[j]), reverse=True)
    seq = [jobs[0]]
    best_c = makespan(seq, p)

    for j in jobs[1:]:
        best_local_c = None
        best_local_seq = None
        for pos in range(len(seq) + 1):
            cand = seq[:pos] + [j] + seq[pos:]
            c = makespan(cand, p)
            if best_local_c is None or c < best_local_c:
                best_local_c = c
                best_local_seq = cand
        seq = best_local_seq
        best_c = best_local_c
    return seq, best_c

instances = load_orlib_flowshop1("flowshop.txt")
keys = list(instances.keys())
print("Toplam instance:", len(keys))
print("İlk 20 instance adı:", keys[:20])

pick = "car1" if "car1" in instances else keys[0]
inst = instances[pick]
print(f"\nSeçilen instance: {pick} (n={inst.n_jobs}, m={inst.n_machines})")

#  NEH
t0 = time.time()
seq, cmax = neh(inst.p)
t1 = time.time()

print("NEH Job order (1-based):", [x+1 for x in seq])
print("Makespan (Cmax):", cmax)
print("Runtime (s):", round(t1 - t0, 5))
def remap_orlib_flowshop1_keys(instances):
    """
    instances: dict returned by load_orlib_flowshop1()
    Returns: new dict with canonical keys: car1..car8, hel1..hel2, reC01..reC41 (odd)
    """
    keys = list(instances.keys())
    if len(keys) != 31:
        raise ValueError(f"Expected 31 instances, got {len(keys)}")

    new = {}

    # 1) Carlier -> car1..car8 (ilk 8)
    for i in range(8):
        new[f"car{i+1}"] = instances[keys[i]]

    # 2) Heller -> hel1..hel2 (sonraki 2)
    new["hel1"] = instances[keys[8]]
    new["hel2"] = instances[keys[9]]

    # 3) Reeves -> reC01, reC03, ..., reC41 (kalan 21)
    odd = list(range(1, 42, 2))  # 1,3,5,...,41 => 21 adet
    for idx, oc in enumerate(odd):
        new[f"reC{oc:02d}"] = instances[keys[10 + idx]]

    return new

instances_raw = load_orlib_flowshop1("flowshop.txt")
instances = remap_orlib_flowshop1_keys(instances_raw)

print(list(instances.keys())[:15])  # kontrol: car1..car8, hel1, hel2, reC01...
inst = instances["car1"]
seq, cmax = neh(inst.p)
print("Cmax:", cmax)
print("Order (1-based):", [x+1 for x in seq])

#Tablo
import time
import pandas as pd

def run_neh_all(instances):
    rows = []
    for name, inst in instances.items():
        t0 = time.time()
        seq, cmax = neh(inst.p)
        t1 = time.time()

        rows.append({
            "instance": name,
            "n_jobs": inst.n_jobs,
            "m_machines": inst.n_machines,
            "Cmax": cmax,
            "runtime_s": t1 - t0,
            "order_1based": " ".join(str(x+1) for x in seq)
        })
    df = pd.DataFrame(rows).sort_values(["n_jobs", "m_machines", "instance"]).reset_index(drop=True)
    return df

df = run_neh_all(instances)

df_short = df[["instance", "n_jobs", "m_machines", "Cmax", "runtime_s"]].copy()
df_short["runtime_s"] = df_short["runtime_s"].map(lambda x: round(x, 6))

df_short

df_short.sort_values("Cmax").head(10)
df_short.sort_values("Cmax", ascending=False).head(10)

#Grafik
import matplotlib.pyplot as plt

# makespan'e göre sırala
df_plot = df_short.sort_values("Cmax")

plt.figure()
plt.plot(df_plot["instance"], df_plot["Cmax"])
plt.xticks(rotation=90)
plt.title("NEH Makespan Results (Cmax) – Flowshop1 Instances")
plt.xlabel("Instance")
plt.ylabel("Makespan (Cmax)")
plt.tight_layout()
plt.show()

best_name = df_short.sort_values("Cmax").iloc[0]["instance"]
inst = instances[best_name]
seq, cmax = neh(inst.p)

print("Best instance:", best_name, "Cmax:", cmax)

import matplotlib.pyplot as plt

def plot_gantt(seq, p, title="NEH Gantt Çizelgesi"):
    m = len(p[0])
    C = [0]*m
    starts = [[] for _ in range(m)]

    for job in seq:
        # Makine 1
        starts[0].append(C[0])
        C[0] += p[job][0]
        # Makine 2..m
        for k in range(1, m):
            s = max(C[k], C[k-1])
            starts[k].append(s)
            C[k] = s + p[job][k]

    plt.figure()
    for k in range(m):
        durations = [p[j][k] for j in seq]
        plt.barh([f"M{k+1}"]*len(seq), durations, left=starts[k])

    plt.title(title)
    plt.xlabel("Zaman")
    plt.ylabel("Makineler")
    plt.tight_layout()
    plt.show()
inst = instances["reC25"]   # remap edilmiş instances sözlüğünde olmalı
seq, cmax = neh(inst.p)

print("Instance: reC25")
print("Cmax:", cmax)
print("Sıra (1-based):", [x+1 for x in seq])

plot_gantt(seq, inst.p, title=f"NEH Gantt Çizelgesi – reC25 (Cmax={cmax})")

import time
import pandas as pd

# 1) Literatür C* (optimal / best-known)

CSTAR = {
  # Carlier (car1..car8)
  "car1": 7038, "car2": 7166, "car3": 7312, "car4": 8003,
  "car5": 7720, "car6": 8505, "car7": 6590, "car8": 8366,
  # Heller (hel1..hel2)
  "hel1": 516, "hel2": 136,
  # Reeves (reC01..reC41 odd)
  "reC01": 1247, "reC03": 1109, "reC05": 1242, "reC07": 1566, "reC09": 1537,
  "reC11": 1431, "reC13": 1930, "reC15": 1950, "reC17": 1902, "reC19": 2093,
  "reC21": 2017, "reC23": 2011, "reC25": 2513, "reC27": 2373, "reC29": 2287,
  "reC31": 3045, "reC33": 3114, "reC35": 3277, "reC37": 4951, "reC39": 5087,
  "reC41": 4960,
}

def rpd_percent(found: int, cstar: int) -> float:
    """Relative Percentage Deviation (RPD%)"""
    return 100.0 * (found - cstar) / cstar

# 2) Tüm instance'larda NEH çalıştırıp tablo üret
def build_comparison_table(instances: dict) -> pd.DataFrame:
    rows = []
    for name, inst in instances.items():
        t0 = time.time()
        seq, cmax = neh(inst.p)              # senin tanımlı NEH fonksiyonu
        runtime = time.time() - t0

        cstar = CSTAR.get(name)
        gap = None if cstar is None else rpd_percent(cmax, cstar)

        rows.append({
            "instance": name,
            "n_jobs": inst.n_jobs,
            "m_machines": inst.n_machines,
            "NEH_Cmax": cmax,
            "C*_literature": cstar,
            "RPD_%": gap,
            "runtime_s": runtime,
            "NEH_order_1based": " ".join(str(x+1) for x in seq)
        })

    df = pd.DataFrame(rows)

    # Düzen: önce car*, hel*, reC* sırası gelsin
    def _sort_key(x: str):
        if x.startswith("car"):
            return (0, int(x[3:]))
        if x.startswith("hel"):
            return (1, int(x[3:]))
        if x.startswith("reC"):
            return (2, int(x[3:]))
        return (9, x)

    df["__k"] = df["instance"].map(_sort_key)
    df = df.sort_values("__k").drop(columns="__k").reset_index(drop=True)

    df["runtime_s"] = df["runtime_s"].map(lambda v: round(v, 6))
    df["RPD_%"] = df["RPD_%"].map(lambda v: None if v is None else round(v, 3))

    return df

df = build_comparison_table(instances)

# 3) kısa tablo
df_short = df[["instance","n_jobs","m_machines","NEH_Cmax","C*_literature","RPD_%","runtime_s"]]
df_short

#GRAFİKLER
import matplotlib.pyplot as plt
import pandas as pd

# N*M hesapla
df["NM"] = df["n_jobs"] * df["m_machines"]

# --- Plot 1: GAP% ---
plt.figure()
plt.scatter(df["NM"], df["GAP_%"])
plt.ylabel("n × m")            
plt.xlabel("Instance Index")   
plt.title("NEH GAP% Analizi")
plt.grid(True)
plt.show()

# --- Plot 2: Runtime ---
plt.figure()
plt.scatter(df["NM"], df["runtime_s"])
plt.ylabel("n × m")
plt.xlabel("Instance Index")
plt.title("n*m vs Çözüm Süresi")
plt.grid(True)
plt.show()
