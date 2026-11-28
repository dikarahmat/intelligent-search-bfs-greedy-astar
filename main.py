"""
main.py - Antarmuka Tkinter untuk simulasi Intelligent Search (BFS, Greedy, A*).
Jalankan: python main.py   (hanya memakai pustaka bawaan Python)
"""
import tkinter as tk
from tkinter import ttk, messagebox

from algorithms import ALGORITHMS, FREE, WALL, MUD, validate
from test_cli import SCENARIOS, parse

ROWS = COLS = 10
CELL = 46

COLORS = {
    FREE: "#ffffff", WALL: "#2b2b2b", MUD: "#b58b5a",
    "visited": "#bfe3f5", "path": "#ffd84d", "start": "#2e9e4f", "goal": "#d9382b",
}
ALGO_NAMES = list(ALGORITHMS.keys())

HOME_TEXT = """SIMULASI PENCARIAN RUTE CERDAS
Mata Kuliah Kecerdasan Buatan - UAS (Kategori B: Intelligent Search)

FUNGSI APLIKASI
Aplikasi membandingkan tiga algoritma pencarian pada grid 10x10:
  - BFS     : menjamin langkah paling sedikit, mengabaikan biaya medan.
  - Greedy  : memilih sel yang tampak paling dekat ke goal (heuristik saja), cepat tetapi belum tentu optimal.
  - A*      : f(n) = g(n) + h(n), menjamin biaya total terkecil.

JENIS SEL
  Jalan putih = biaya 1 | Lumpur cokelat = biaya 3 | Tembok hitam = tidak bisa dilewati.
  Gerakan 4 arah (atas, bawah, kiri, kanan). Heuristik: jarak Manhattan.

CARA PENGGUNAAN
  1. Buka tab "Simulasi".
  2. Pilih alat (Start / Goal / Tembok / Lumpur / Hapus), lalu klik atau seret di grid.
     Atau pilih "Skenario contoh" dan tekan Muat.
  3. Tekan "Jalankan". Semua algoritma dihitung dan dibandingkan pada tabel.
  4. Klik salah satu baris tabel untuk melihat animasi algoritma tersebut di grid.
  5. "Reset Hasil" menghapus hasil (peta tetap). "Kosongkan Grid" mengosongkan peta.

LEGENDA WARNA HASIL
  Biru muda = sel yang dikunjungi | Kuning = rute akhir | Hijau = Start | Merah = Goal
"""


class App(tk.Tk):
    def __init__(self):
        super().__init__()
        self.title("UAS AI - Simulasi Intelligent Search (BFS, Greedy, A*)")
        self.resizable(False, False)

        self.grid_data = [[FREE] * COLS for _ in range(ROWS)]
        self.start = None
        self.goal = None
        self.results = {}
        self.anim_job = None
        self.overlay = {}  # (r,c) -> "visited" | "path"

        self.tool = tk.StringVar(value="start")
        self.speed = tk.IntVar(value=40)

        nb = ttk.Notebook(self)
        nb.pack(fill="both", expand=True)
        home = ttk.Frame(nb, padding=12)
        sim = ttk.Frame(nb, padding=8)
        nb.add(home, text="Beranda")
        nb.add(sim, text="Simulasi")

        tk.Label(home, text=HOME_TEXT, justify="left", anchor="nw",
                 font=("Segoe UI", 10)).pack(fill="both", expand=True)
        ttk.Button(home, text="Mulai Simulasi",
                   command=lambda: nb.select(sim)).pack(pady=6)

        self._build_sim(sim)
        self.redraw()

    # ---------- UI ----------
    def _build_sim(self, parent):
        left = ttk.Frame(parent)
        left.grid(row=0, column=0, sticky="n")
        right = ttk.Frame(parent, padding=(10, 0))
        right.grid(row=0, column=1, sticky="n")

        self.canvas = tk.Canvas(left, width=COLS * CELL, height=ROWS * CELL,
                                bg="white", highlightthickness=1, highlightbackground="#888")
        self.canvas.pack()
        self.canvas.bind("<Button-1>", self.on_click)
        self.canvas.bind("<B1-Motion>", self.on_click)
        self.status = tk.StringVar(value="Pilih alat lalu klik grid. Tentukan Start dan Goal.")
        tk.Label(left, textvariable=self.status, anchor="w", wraplength=COLS * CELL,
                 justify="left", fg="#333").pack(fill="x", pady=(6, 0))

        tools = ttk.LabelFrame(right, text="Alat gambar", padding=6)
        tools.pack(fill="x")
        for text, val in [("Start", "start"), ("Goal", "goal"), ("Tembok", "wall"),
                          ("Lumpur (biaya 3)", "mud"), ("Hapus", "erase")]:
            ttk.Radiobutton(tools, text=text, value=val, variable=self.tool).pack(anchor="w")

        sc = ttk.LabelFrame(right, text="Skenario contoh", padding=6)
        sc.pack(fill="x", pady=6)
        self.scn_var = tk.StringVar(value=list(SCENARIOS.keys())[0])
        ttk.Combobox(sc, textvariable=self.scn_var, values=list(SCENARIOS.keys()),
                     state="readonly", width=34).pack(fill="x")
        ttk.Button(sc, text="Muat", command=self.load_scenario).pack(anchor="e", pady=(4, 0))

        ctl = ttk.LabelFrame(right, text="Kontrol", padding=6)
        ctl.pack(fill="x")
        ttk.Button(ctl, text="Jalankan", command=self.run).pack(fill="x")
        ttk.Button(ctl, text="Reset Hasil", command=self.reset_results).pack(fill="x", pady=2)
        ttk.Button(ctl, text="Kosongkan Grid", command=self.clear_grid).pack(fill="x")
        ttk.Label(ctl, text="Kecepatan animasi (ms/sel)").pack(anchor="w", pady=(6, 0))
        ttk.Scale(ctl, from_=5, to=200, variable=self.speed, orient="horizontal").pack(fill="x")

        res = ttk.LabelFrame(right, text="Hasil perbandingan (klik baris untuk animasi)", padding=6)
        res.pack(fill="x", pady=6)
        cols = ("algo", "langkah", "biaya", "visit", "waktu")
        self.tree = ttk.Treeview(res, columns=cols, show="headings", height=3)
        for c, t, w in zip(cols, ("Algoritma", "Langkah", "Biaya", "Dikunjungi", "Waktu (ms)"),
                           (75, 60, 55, 80, 80)):
            self.tree.heading(c, text=t)
            self.tree.column(c, width=w, anchor="center")
        self.tree.pack(fill="x")
        self.tree.bind("<<TreeviewSelect>>", self.on_select_row)
        self.analysis = tk.StringVar(value="")
        tk.Label(res, textvariable=self.analysis, justify="left", anchor="w",
                 wraplength=370, fg="#1a4a7a").pack(fill="x", pady=(6, 0))

    # ---------- Gambar ----------
    def redraw(self):
        self.canvas.delete("all")
        for r in range(ROWS):
            for c in range(COLS):
                x0, y0 = c * CELL, r * CELL
                kind = self.overlay.get((r, c))
                base = self.grid_data[r][c]
                if base == WALL:
                    color = COLORS[WALL]
                elif kind == "path":
                    color = COLORS["path"]
                elif kind == "visited":
                    color = COLORS["visited"]
                else:
                    color = COLORS[base]
                self.canvas.create_rectangle(x0, y0, x0 + CELL, y0 + CELL, fill=color, outline="#c8c8c8")
                if base == MUD:
                    self.canvas.create_text(x0 + CELL - 9, y0 + 9, text="3", fill="#fff", font=("Segoe UI", 8))
                for pos, key, label in ((self.start, "start", "S"), (self.goal, "goal", "G")):
                    if pos == (r, c):
                        self.canvas.create_rectangle(x0 + 3, y0 + 3, x0 + CELL - 3, y0 + CELL - 3,
                                                     fill=COLORS[key], outline="")
                        self.canvas.create_text(x0 + CELL // 2, y0 + CELL // 2, text=label,
                                                fill="white", font=("Segoe UI", 14, "bold"))

    # ---------- Interaksi ----------
    def on_click(self, e):
        c, r = e.x // CELL, e.y // CELL
        if not (0 <= r < ROWS and 0 <= c < COLS):
            return
        self.stop_anim()
        self.overlay = {}
        tool = self.tool.get()
        if tool == "start":
            self.grid_data[r][c] = FREE if self.grid_data[r][c] == WALL else self.grid_data[r][c]
            if self.goal == (r, c):
                self.goal = None
            self.start = (r, c)
        elif tool == "goal":
            self.grid_data[r][c] = FREE if self.grid_data[r][c] == WALL else self.grid_data[r][c]
            if self.start == (r, c):
                self.start = None
            self.goal = (r, c)
        else:
            if self.start == (r, c) and tool in ("wall",):
                self.start = None
            if self.goal == (r, c) and tool in ("wall",):
                self.goal = None
            self.grid_data[r][c] = {"wall": WALL, "mud": MUD, "erase": FREE}[tool]
        self.redraw()

    def load_scenario(self):
        self.stop_anim()
        grid, s, g = parse(SCENARIOS[self.scn_var.get()])
        self.grid_data, self.start, self.goal = grid, s, g
        self.reset_results()
        self.status.set(f"Skenario dimuat: {self.scn_var.get()}. Tekan Jalankan.")

    def clear_grid(self):
        self.stop_anim()
        self.grid_data = [[FREE] * COLS for _ in range(ROWS)]
        self.start = self.goal = None
        self.reset_results()
        self.status.set("Grid dikosongkan. Tentukan Start dan Goal.")

    def reset_results(self):
        self.stop_anim()
        self.results = {}
        self.overlay = {}
        self.tree.delete(*self.tree.get_children())
        self.analysis.set("")
        self.redraw()

    # ---------- Proses AI ----------
    def run(self):
        self.stop_anim()
        err = validate(self.grid_data, self.start, self.goal)
        if err:
            messagebox.showerror("Input tidak valid", err)
            self.status.set("Error: " + err)
            return
        self.results = {name: fn(self.grid_data, self.start, self.goal)
                        for name, fn in ALGORITHMS.items()}
        self.tree.delete(*self.tree.get_children())
        for name, r in self.results.items():
            self.tree.insert("", "end", iid=name, values=(
                name,
                r["steps"] if r["found"] else "-",
                r["cost"] if r["found"] else "-",
                r["visited_count"],
                f"{r['time_ms']:.3f}"))
        self.write_analysis()
        if not any(r["found"] for r in self.results.values()):
            messagebox.showwarning("Rute tidak ditemukan",
                                   "Tidak ada jalur dari Start ke Goal. Ubah posisi tembok.")
            self.status.set("Tidak ada rute dari Start ke Goal.")
            self.overlay = {}
            self.redraw()
            return
        self.tree.selection_set("A*")  # memicu animasi A*
        self.status.set("Selesai. Klik baris tabel untuk melihat animasi tiap algoritma.")

    def write_analysis(self):
        found = {n: r for n, r in self.results.items() if r["found"]}
        if not found:
            self.analysis.set("Tidak ada algoritma yang menemukan rute.")
            return
        best_cost = min(r["cost"] for r in found.values())
        best_visit = min(r["visited_count"] for r in found.values())
        opt = [n for n, r in found.items() if r["cost"] == best_cost]
        eff = [n for n, r in found.items() if r["visited_count"] == best_visit]
        sub = [n for n, r in found.items() if r["cost"] > best_cost]
        txt = f"Biaya terendah: {best_cost} ({', '.join(opt)}). Node paling sedikit: {best_visit} ({', '.join(eff)})."
        if sub:
            txt += f" Tidak optimal: {', '.join(sub)}."
        self.analysis.set(txt)

    # ---------- Animasi ----------
    def on_select_row(self, _):
        sel = self.tree.selection()
        if sel and sel[0] in self.results:
            self.animate(sel[0])

    def stop_anim(self):
        if self.anim_job is not None:
            self.after_cancel(self.anim_job)
            self.anim_job = None

    def animate(self, name):
        self.stop_anim()
        self.overlay = {}
        self.redraw()
        r = self.results[name]
        order, path = r["visited_order"], r["path"]
        delay = max(1, int(self.speed.get()))

        def step_visit(i=0):
            if i < len(order):
                self.overlay[order[i]] = "visited"
                self.redraw()
                self.anim_job = self.after(delay, step_visit, i + 1)
            else:
                step_path(0)

        def step_path(i):
            if not r["found"]:
                self.anim_job = None
                self.status.set(f"{name}: tidak menemukan rute ({r['visited_count']} node dijelajahi).")
                return
            if i < len(path):
                self.overlay[path[i]] = "path"
                self.redraw()
                self.anim_job = self.after(delay, step_path, i + 1)
            else:
                self.anim_job = None
                self.status.set(f"{name}: {r['steps']} langkah, biaya {r['cost']}, "
                                f"{r['visited_count']} node dikunjungi.")

        step_visit()


if __name__ == "__main__":
    App().mainloop()
