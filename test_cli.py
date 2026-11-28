"""test_cli.py - Pengujian modul inti lewat terminal (6 skenario, grid 10x10).

Jalankan:
  python test_cli.py          -> tabel hasil 6 skenario + uji validasi + uji otomatis (assert)
  python test_cli.py --bench  -> ditambah benchmark 200 peta acak (verifikasi optimalitas A*)

Legenda peta: . jalan | # tembok | ~ lumpur | S start | G goal
"""
import random
import sys

from algorithms import run_all, uniform_cost, a_star, bfs, greedy_best_first, FREE as F, WALL as W, MUD as M

def parse(rows):
    m = {".": F, "#": W, "~": M}
    grid, start, goal = [], None, None
    for r, line in enumerate(rows):
        row = []
        for c, ch in enumerate(line):
            if ch == "S": start = (r, c); ch = "."
            if ch == "G": goal = (r, c); ch = "."
            row.append(m[ch])
        grid.append(row)
    return grid, start, goal

SCENARIOS = {
 "1. Rute lurus (tanpa hambatan)": [
  "S.........","..........","..........","..........","..........",
  "..........","..........","..........","..........",".........G"],
 "2. Labirin dengan tembok": [
  "S.#.......","..#.####..","..#....#..","..####.#..","......#...",
  ".####.#.#.",".#....#.#.",".#.####.#.",".#......#.","...####..G"],
 "3. Tidak ada jalur (goal terkurung)": [
  "S.........","..........","..........","..........","......###.",
  "......#G#.","......###.","..........","..........",".........."],
 "4. Medan berbobot (lumpur)": [
  "S.........","..........","~~~~~~~~~.","~~~~~~~~~.","~~~~~~~~~.",
  "~~~~~~~~~.","~~~~~~~~~.","~~~~~~~~~.","~~~~~~~~~.",".........G"],
 "5. Start dekat goal": [
  "..........","..........","..........","..........","....SG....",
  "..........","..........","..........","..........",".........."],
 "6. Peta kustom (satu lumpur, satu tembok)": [
  "..S.......","..........","..........","..........","..~.......",
  "..........","..........","..........","..#....G..",".........."],
}

# Hasil yang DIHARAPKAN per skenario: (langkah, biaya) per algoritma; None = tidak ada rute.
EXPECTED = {
 "1": {"BFS": (18, 18), "Greedy": (18, 18), "A*": (18, 18)},
 "2": {"BFS": (20, 20), "Greedy": (20, 20), "A*": (20, 20)},
 "3": {"BFS": None, "Greedy": None, "A*": None},
 "4": {"BFS": (18, 32), "Greedy": (18, 32), "A*": (18, 18)},
 "5": {"BFS": (1, 1), "Greedy": (1, 1), "A*": (1, 1)},
 "6": {"BFS": (13, 15), "Greedy": (13, 15), "A*": (13, 13)},
}

def run_scenarios():
    for name, rows in SCENARIOS.items():
        grid, s, g = parse(rows)
        err, results = run_all(grid, s, g)
        print(f"\n=== {name} | start={s} goal={g} ===")
        if err:
            print("ERROR:", err); continue
        print(f"{'Algoritma':<8}{'Ketemu':<8}{'Langkah':<9}{'Biaya':<7}{'Dikunjungi':<12}{'Waktu(ms)':<10}")
        for r in results:
            print(f"{r['algorithm']:<8}{str(r['found']):<8}{str(r['steps']):<9}"
                  f"{str(r['cost']):<7}{r['visited_count']:<12}{r['time_ms']:<10.3f}")


def run_validation():
    print("\n=== Uji validasi input ===")
    grid, s, g = parse(SCENARIOS["5. Start dekat goal"])
    cases = {
        "V1 start None": (grid, None, g),
        "V2 goal None": (grid, s, None),
        "V3 goal di luar grid": (grid, s, (20, 20)),
        "V4 start di tembok": ([[1] + row[1:] for row in grid], (0, 0), g),
        "V5 start = goal": (grid, s, s),
        "V6 grid kosong": ([], s, g),
        "V7 grid tidak persegi": ([row[:] for row in grid[:-1]] + [grid[-1][:5]], s, g),
    }
    for label, (gr, st, go) in cases.items():
        msg = run_all(gr, st, go)[0]
        print(f"{label:<24} -> {msg}")
        assert msg is not None, f"{label}: seharusnya ditolak"


def run_assertions():
    """Uji otomatis: hasil aktual harus sama dengan EXPECTED dan A* == UCS (biaya)."""
    for name, rows in SCENARIOS.items():
        key = name.split(".")[0]
        grid, s, g = parse(rows)
        _, results = run_all(grid, s, g)
        oracle = uniform_cost(grid, s, g)
        for r in results:
            exp = EXPECTED[key][r["algorithm"]]
            got = (r["steps"], r["cost"]) if r["found"] else None
            assert got == exp, f"Skenario {key} {r['algorithm']}: harapan {exp}, aktual {got}"
        astar = next(r for r in results if r["algorithm"] == "A*")
        assert astar["found"] == oracle["found"] and astar["cost"] == oracle["cost"], \
            f"Skenario {key}: biaya A* berbeda dari UCS"
    print("\n[OK] 6 skenario sesuai harapan dan biaya A* = biaya UCS pada semua skenario.")


def random_grid(rng, p_wall=0.25, p_mud=0.20, n=10):
    grid = [[W if rng.random() < p_wall else (M if rng.random() < p_mud else F)
             for _ in range(n)] for _ in range(n)]
    free = [(r, c) for r in range(n) for c in range(n) if grid[r][c] != W]
    if len(free) < 2:
        return None
    start, goal = rng.sample(free, 2)
    return grid, start, goal


def run_benchmark(trials=200, seed=2026):
    """Benchmark pada peta acak: verifikasi optimalitas A* terhadap UCS dan bandingkan efisiensi."""
    rng = random.Random(seed)
    stats = {"n": 0, "unreach": 0, "astar_opt": 0, "bfs_opt": 0, "greedy_opt": 0,
             "vis": {"BFS": 0, "Greedy": 0, "A*": 0, "UCS": 0}, "cost_excess": {"BFS": 0, "Greedy": 0}}
    while stats["n"] + stats["unreach"] < trials:
        case = random_grid(rng)
        if case is None:
            continue
        grid, s, g = case
        ref = uniform_cost(grid, s, g)
        if not ref["found"]:
            stats["unreach"] += 1
            for fn in (bfs, greedy_best_first, a_star):
                assert not fn(grid, s, g)["found"]
            continue
        rb, rg, ra = bfs(grid, s, g), greedy_best_first(grid, s, g), a_star(grid, s, g)
        assert ra["cost"] == ref["cost"], f"A* tidak optimal pada seed {seed}: {ra['cost']} vs {ref['cost']}"
        stats["n"] += 1
        stats["astar_opt"] += ra["cost"] == ref["cost"]
        stats["bfs_opt"] += rb["cost"] == ref["cost"]
        stats["greedy_opt"] += rg["cost"] == ref["cost"]
        stats["cost_excess"]["BFS"] += rb["cost"] - ref["cost"]
        stats["cost_excess"]["Greedy"] += rg["cost"] - ref["cost"]
        for k, r in (("BFS", rb), ("Greedy", rg), ("A*", ra), ("UCS", ref)):
            stats["vis"][k] += r["visited_count"]
    n = stats["n"]
    print(f"\n=== Benchmark {trials} peta acak 10x10 (seed {seed}; dinding 25%, lumpur 20%) ===")
    print(f"Peta dapat dijangkau: {n} | tanpa rute: {stats['unreach']}")
    print(f"{'Algoritma':<10}{'Optimal (%)':<14}{'Rata2 node':<12}{'Rata2 kelebihan biaya':<22}")
    print(f"{'BFS':<10}{100*stats['bfs_opt']/n:<14.1f}{stats['vis']['BFS']/n:<12.1f}{stats['cost_excess']['BFS']/n:<22.2f}")
    print(f"{'Greedy':<10}{100*stats['greedy_opt']/n:<14.1f}{stats['vis']['Greedy']/n:<12.1f}{stats['cost_excess']['Greedy']/n:<22.2f}")
    print(f"{'A*':<10}{100*stats['astar_opt']/n:<14.1f}{stats['vis']['A*']/n:<12.1f}{0:<22.2f}")
    print(f"{'UCS':<10}{100.0:<14.1f}{stats['vis']['UCS']/n:<12.1f}{0:<22.2f}")
    print("[OK] A* optimal (biaya sama dengan UCS) pada seluruh peta yang dapat dijangkau.")
    return stats


if __name__ == "__main__":
    run_scenarios()
    run_validation()
    run_assertions()
    if "--bench" in sys.argv:
        run_benchmark()
