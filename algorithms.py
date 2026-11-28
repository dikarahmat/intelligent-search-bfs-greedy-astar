"""
algorithms.py - Modul inti AI: Intelligent Search (BFS, Greedy Best-First, A*)

Model lingkungan:
  - Grid 2D berisi kode sel: 0 = jalan biasa (biaya 1), 2 = lumpur (biaya 3), 1 = tembok.
  - Biaya dihitung saat MASUK ke sebuah sel.
  - Gerakan 4 arah (atas, bawah, kiri, kanan).

Setiap algoritma mengembalikan dict hasil dengan kunci:
  found, path, cost, steps, visited_count, visited_order, time_ms, algorithm
"""
import heapq
import time
from collections import deque

FREE, WALL, MUD = 0, 1, 2
TERRAIN_COST = {FREE: 1, MUD: 3}
DIRECTIONS = [(-1, 0), (1, 0), (0, -1), (0, 1)]  # atas, bawah, kiri, kanan


def validate(grid, start, goal):
    """Validasi input. Mengembalikan pesan error (str) atau None bila valid."""
    if not grid or not grid[0]:
        return "Grid kosong."
    if start is None:
        return "Titik START belum ditentukan."
    if goal is None:
        return "Titik GOAL belum ditentukan."
    rows, cols = len(grid), len(grid[0])
    if any(len(row) != cols for row in grid):
        return "Grid tidak persegi panjang (jumlah kolom antar-baris berbeda)."
    for row in grid:
        if any(cell not in (FREE, WALL, MUD) for cell in row):
            return "Grid memuat kode sel yang tidak dikenal."
    for name, (r, c) in (("START", start), ("GOAL", goal)):
        if not (0 <= r < rows and 0 <= c < cols):
            return f"Titik {name} berada di luar grid."
        if grid[r][c] == WALL:
            return f"Titik {name} berada di atas tembok."
    if start == goal:
        return "Titik START dan GOAL berada pada sel yang sama."
    return None


def neighbors(grid, node):
    """Tetangga valid (bukan tembok, dalam batas) beserta biaya masuknya."""
    rows, cols = len(grid), len(grid[0])
    r, c = node
    for dr, dc in DIRECTIONS:
        nr, nc = r + dr, c + dc
        if 0 <= nr < rows and 0 <= nc < cols and grid[nr][nc] != WALL:
            yield (nr, nc), TERRAIN_COST[grid[nr][nc]]


def manhattan(a, b):
    """Heuristik: jarak Manhattan. Admissible karena biaya minimum per langkah = 1."""
    return abs(a[0] - b[0]) + abs(a[1] - b[1])


def reconstruct_path(came_from, start, goal):
    path, node = [], goal
    while node is not None:
        path.append(node)
        node = came_from[node]
    path.reverse()
    return path


def path_cost(grid, path):
    """Total biaya rute (biaya masuk tiap sel, start tidak dihitung)."""
    return sum(TERRAIN_COST[grid[r][c]] for r, c in path[1:])


def _result(name, grid, path, visited_order, t0):
    elapsed = (time.perf_counter() - t0) * 1000
    found = path is not None
    return {
        "algorithm": name,
        "found": found,
        "path": path or [],
        "cost": path_cost(grid, path) if found else None,
        "steps": len(path) - 1 if found else None,
        "visited_count": len(visited_order),
        "visited_order": visited_order,
        "time_ms": elapsed,
    }


def bfs(grid, start, goal):
    """Breadth-First Search: optimal untuk JUMLAH LANGKAH, mengabaikan biaya medan."""
    t0 = time.perf_counter()
    queue = deque([start])
    came_from = {start: None}
    visited_order = []
    while queue:
        node = queue.popleft()
        visited_order.append(node)
        if node == goal:
            return _result("BFS", grid, reconstruct_path(came_from, start, goal), visited_order, t0)
        for nb, _ in neighbors(grid, node):
            if nb not in came_from:
                came_from[nb] = node
                queue.append(nb)
    return _result("BFS", grid, None, visited_order, t0)


def greedy_best_first(grid, start, goal):
    """Greedy Best-First: prioritas hanya h(n). Cepat, tetapi tidak menjamin optimal."""
    t0 = time.perf_counter()
    counter = 0  # tie-breaker agar urutan deterministik
    heap = [(manhattan(start, goal), counter, start)]
    came_from = {start: None}
    closed = set()
    visited_order = []
    while heap:
        _, _, node = heapq.heappop(heap)
        if node in closed:
            continue
        closed.add(node)
        visited_order.append(node)
        if node == goal:
            return _result("Greedy", grid, reconstruct_path(came_from, start, goal), visited_order, t0)
        for nb, _ in neighbors(grid, node):
            if nb not in came_from:
                came_from[nb] = node
                counter += 1
                heapq.heappush(heap, (manhattan(nb, goal), counter, nb))
    return _result("Greedy", grid, None, visited_order, t0)


def a_star(grid, start, goal):
    """A*: f(n) = g(n) + h(n). Optimal terhadap BIAYA karena h admissible."""
    t0 = time.perf_counter()
    counter = 0
    g = {start: 0}
    came_from = {start: None}
    h0 = manhattan(start, goal)
    heap = [(h0, h0, counter, start)]  # (f, h, urutan, node): seri f -> pilih h terkecil
    closed = set()
    visited_order = []
    while heap:
        _, _, _, node = heapq.heappop(heap)
        if node in closed:
            continue
        closed.add(node)
        visited_order.append(node)
        if node == goal:
            return _result("A*", grid, reconstruct_path(came_from, start, goal), visited_order, t0)
        for nb, step_cost in neighbors(grid, node):
            new_g = g[node] + step_cost
            if nb not in g or new_g < g[nb]:
                g[nb] = new_g
                came_from[nb] = node
                counter += 1
                h = manhattan(nb, goal)
                heapq.heappush(heap, (new_g + h, h, counter, nb))
    return _result("A*", grid, None, visited_order, t0)


def uniform_cost(grid, start, goal):
    """Uniform-Cost Search (Dijkstra): prioritas hanya g(n). Selalu optimal terhadap biaya.

    TIDAK ditampilkan di antarmuka. Dipakai sebagai PEMBANDING KEBENARAN (oracle) pada
    pengujian otomatis: biaya rute A* harus sama dengan biaya rute UCS.
    """
    t0 = time.perf_counter()
    counter = 0
    g = {start: 0}
    came_from = {start: None}
    heap = [(0, counter, start)]
    closed = set()
    visited_order = []
    while heap:
        _, _, node = heapq.heappop(heap)
        if node in closed:
            continue
        closed.add(node)
        visited_order.append(node)
        if node == goal:
            return _result("UCS", grid, reconstruct_path(came_from, start, goal), visited_order, t0)
        for nb, step_cost in neighbors(grid, node):
            new_g = g[node] + step_cost
            if nb not in g or new_g < g[nb]:
                g[nb] = new_g
                came_from[nb] = node
                counter += 1
                heapq.heappush(heap, (new_g, counter, nb))
    return _result("UCS", grid, None, visited_order, t0)


ALGORITHMS = {"BFS": bfs, "Greedy": greedy_best_first, "A*": a_star}


def run_all(grid, start, goal):
    """Jalankan semua algoritma. Mengembalikan (error, list_hasil)."""
    err = validate(grid, start, goal)
    if err:
        return err, []
    return None, [fn(grid, start, goal) for fn in ALGORITHMS.values()]
