# Simulasi Pencarian Rute Cerdas (BFS, Greedy Best-First, A*)

UAS Kecerdasan Buatan — Proyek Pengembangan Aplikasi Cerdas
**Kategori B: Intelligent Search**

| | |
|---|---|
| Nama | Dika Rahmat Fadillah |
| NIM | 241011400525 |
| Kelas | 03TPLP013 |
| Program studi | Teknik Informatika |
| Dosen pengampu | Hardiansyah, S.Kom., M.M., M.Kom. |
| Tahun akademik | 2026/2027 Ganjil |

## Deskripsi

Aplikasi desktop (Tkinter) yang mencari rute dari titik **Start** ke **Goal** pada grid 10 × 10
yang memuat tembok dan medan berbiaya berbeda, lalu membandingkan tiga algoritma:

| Algoritma | Prinsip | Optimal terhadap biaya? |
|---|---|---|
| BFS | Menjelajah per lapisan, mengabaikan biaya medan | Tidak |
| Greedy Best-First | Prioritas hanya heuristik h(n) | Tidak |
| A* | Prioritas f(n) = g(n) + h(n) | Ya (heuristik admissible) |

Jenis sel: jalan (biaya 1), lumpur (biaya 3), tembok (tidak dapat dilewati).
Gerakan 4 arah. Heuristik: jarak Manhattan.

## Fitur

- Beranda berisi petunjuk penggunaan
- Grid interaktif: klik atau seret untuk Start, Goal, Tembok, Lumpur, Hapus
- 6 skenario contoh siap muat
- Tabel perbandingan: langkah, biaya, node dikunjungi, waktu eksekusi
- Animasi penjelajahan dan rute (klik baris tabel)
- Validasi masukan dan penanganan rute tidak ditemukan
- Reset Hasil dan Kosongkan Grid untuk pengujian berulang

## Struktur Berkas

| Berkas | Fungsi |
|---|---|
| `algorithms.py` | Modul inti AI: BFS, Greedy, A*, validasi, dan UCS (Dijkstra) sebagai pembanding kebenaran pengujian |
| `main.py` | Antarmuka Tkinter dan animasi |
| `test_cli.py` | Pengujian otomatis: 6 skenario (dengan `assert`), uji validasi, dan benchmark peta acak |

## Cara Menjalankan

Kebutuhan: **Python 3.10+** (diuji pada Python 3.12). Tidak ada pustaka tambahan yang perlu dipasang
(hanya pustaka standar: `tkinter`, `heapq`, `collections`, `time`).

```bash
# Antarmuka grafis
python main.py

# Pengujian lewat terminal (6 skenario + validasi + assert otomatis)
python test_cli.py

# Ditambah benchmark 200 peta acak (verifikasi A* = UCS)
python test_cli.py --bench
```

Jika muncul `No module named 'tkinter'`, pasang ulang Python dan pastikan opsi **tcl/tk** ikut terpasang
(di Linux: `sudo apt install python3-tk`).

## Cara Penggunaan Singkat

1. Buka tab **Simulasi**.
2. Pilih alat (Start / Goal / Tembok / Lumpur / Hapus), lalu klik atau seret di grid. Atau pilih skenario contoh lalu **Muat**.
3. Tekan **Jalankan**. Ketiga algoritma dihitung dan dibandingkan di tabel.
4. Klik baris tabel untuk melihat animasi algoritma tersebut.

Legenda: biru muda = node dikunjungi, kuning = rute akhir, hijau = Start, merah = Goal.

## Hasil Pengujian Ringkas

| Skenario | BFS (biaya / node) | Greedy (biaya / node) | A* (biaya / node) |
|---|---|---|---|
| 1. Rute lurus | 18 / 100 | 18 / 19 | 18 / 19 |
| 2. Labirin | 20 / 39 | 20 / 21 | 20 / 32 |
| 3. Tidak ada jalur | tidak ada rute | tidak ada rute | tidak ada rute |
| 4. Medan lumpur | 32 / 100 | 32 / 19 | **18** / 19 |
| 5. Start dekat Goal | 1 / 5 | 1 / 2 | 1 / 2 |
| 6. Peta kustom | 15 / 91 | 15 / 14 | **13** / 14 |

Pada medan berbobot (skenario 4 dan 6), hanya A* yang menghasilkan biaya minimum. Detail lengkap ada di laporan.

### Verifikasi optimalitas (`python test_cli.py --bench`)

A* dibandingkan dengan Uniform-Cost Search (UCS/Dijkstra) pada 200 peta acak 10 × 10 (seed 2026, tembok 25%, lumpur 20%).
178 peta memiliki rute, 22 peta tidak memiliki rute (ketiga algoritma sama-sama menyatakan tidak ada).

| Algoritma | Rute optimal | Rata-rata node | Rata-rata kelebihan biaya |
|---|---|---|---|
| BFS | 64,0% | 36,4 | 0,96 |
| Greedy | 59,0% | 10,1 | 1,35 |
| A* | **100%** | 13,8 | 0,00 |
| UCS (pembanding) | 100% | 36,3 | 0,00 |

## Penggunaan AI Generatif

Claude (Anthropic) digunakan sebagai alat bantu untuk merancang struktur proyek, membantu penulisan kode, dan menyusun draf laporan, serta meninjau konsistensi kode, laporan, dan presentasi.
Seluruh kode telah dijalankan, diuji, dan dipahami oleh penulis.

## Referensi

- Russell, S., & Norvig, P. (2021). *Artificial Intelligence: A Modern Approach* (4th ed.). Pearson.
- Hart, P. E., Nilsson, N. J., & Raphael, B. (1968). A formal basis for the heuristic determination of minimum cost paths. *IEEE Trans. Systems Science and Cybernetics, 4*(2), 100–107.
- Dokumentasi Python 3: https://docs.python.org/3/
