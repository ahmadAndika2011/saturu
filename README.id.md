# Saturu

[English](README.md)

Tutor AI yang menjelaskan setiap langkah soal SAT Math, bukan cuma jawabannya.

Dibuat untuk **Cosmo Hacks 2026** (Tech for Student & Community Life). Divisi: TODO

## Apa yang dilakukan

Saturu menerima soal SAT Math dalam bentuk soal terbuka (tanpa pilihan jawaban), lalu menjelaskan cara menyelesaikannya langkah demi langkah sampai ketemu jawaban akhirnya.

Semua model adalah jaringan saraf kecil yang dilatih dari nol dengan Keras. Tidak memakai API AI luar dan tidak memakai model pretrained. Training dan pemakaian model berjalan lokal di NVIDIA Jetson Orin Nano.

## Cara kerja

```
soal ──► cleaning ──► router (materi apa?) ──► model ahli untuk materi itu ──► penjelasan langkah demi langkah
```

1. **Router** (selesai): membaca soal dan memilih materi SAT Math yang cocok.
2. **Model ahli** (sedang dikerjakan): satu model per materi yang menulis penjelasannya. Sejauh ini lima materi sudah dilatih (lihat tabel status materi di bawah).
3. **Aplikasi** (rencana): halaman web tempat siswa mengetik soal.

### 15 materi

| Aljabar | Matematika lanjutan | Pemecahan masalah & data | Geometri |
|---|---|---|---|
| Persamaan linear | Fungsi | Rasio dan laju | Sudut |
| Pertidaksamaan linear | Persamaan kuadrat | Persentase | Segitiga sebangun |
| Sistem persamaan | | Statistik | Luas dan keliling |
| Gradien dan garis | | Peluang | Lingkaran |
| | | | Segitiga siku-siku |

Label di data memakai nama bahasa Inggris (misalnya `Linear equations`, `Geometry: circles`).

### Router

Model router yang tersimpan dan `master-data-v3.csv` masih punya 16 label: 15 materi di atas ditambah satu materi yang tidak lagi menjadi bagian project.

Router adalah gabungan (ensemble) dua classifier. Keduanya memakai resep yang sama (TF-IDF → Dense 128 → softmax, dropout, L2, label smoothing), tapi cara membaca soalnya berbeda:

- **Model kata**: TF-IDF dari kata dan pasangan kata (20.000 token).
- **Model huruf**: TF-IDF dari potongan 3-5 huruf (30.000 token). Pola seperti `f(`, `^2`, atau `%` tetap terbaca walaupun kalimatnya pendek atau tidak biasa.

Prediksi akhir adalah rata-rata probabilitas dua model itu.

Sebelum training, setiap soal dibersihkan: huruf kecil, simbol seperti `²`, `≥`, `√`, `π`, `°` diubah jadi teks, dan semua angka diganti `0` (kecuali angka setelah `^`, misalnya `^2`). Dengan begitu router belajar kalimat khas setiap materi, bukan angka tertentu.

Hasil:

| Model | Test split (6.400 soal, template belum pernah dilihat) | 200 soal ujian baru |
|---|---|---|
| Kata | 98,27% | 188/200 (94%) |
| Huruf | 98,50% | 190/200 (95%) |
| **Ensemble** | 98,23% | **192/200 (96%)** |

Soal ujian ditulis terpisah dari data training dan tidak pernah dipakai untuk training.

### Model ahli

Setiap materi punya Transformer kecil tingkat huruf (4 blok, 128 dimensi, sekitar 850.000 parameter). Model membaca soal lalu menulis penjelasan huruf demi huruf. Selama menulis, kalkulator kecil (`ai/ipynb/calculator.py`) memeriksa setiap hitungan yang selesai ditulis dan membetulkan angkanya kalau salah.

| Materi | Data training | Status | Nilai di soal ujian baru |
|---|---|---|---|
| Persamaan linear | 50.000 soal | sudah dilatih | 160/200 (dua ujian: 83 dan 77 dari 100) |
| Pertidaksamaan linear | 50.000 soal | sudah dilatih | 86/100 (versi pertama: 68) |
| Sistem persamaan | 50.000 soal | sudah dilatih | 83/100 (versi pertama: 36) |
| Gradien dan garis | 50.000 soal | sudah dilatih | 93/100 (versi pertama: 72) |
| Fungsi | 50.000 soal | sudah dilatih | 91/100 |
| Persamaan kuadrat | 31.008 baris tanpa penjelasan | belum dilatih | - |
| 9 materi lainnya | belum ada | belum dikerjakan | - |

Untuk pertidaksamaan linear, sistem persamaan, serta gradien dan garis, data diperbaiki dari kesalahan di ujian yang sama, jadi nilainya agak optimistis.

`quadratics.csv` hanya punya kolom `question`, `answer`, dan `subtype`. Notebook juga butuh `explanation` dan `split`, jadi belum bisa dilatih dari file ini.

## Struktur project

```
ai/
  datasets/
    master-data-v3.csv     data training router: 64.000 soal (question, topic, split)
    <materi>.csv           data training model ahli: 50.000 soal per materi yang sudah dilatih
                           (question, explanation, answer, subtype, template_id, split)
    ujian/ujian_<materi>.csv  satu ujian 100 soal per materi (question, answer, subtype)
  ipynb/
    router_training.ipynb  melatih dan mengevaluasi router
    <materi>.ipynb         melatih dan menguji model ahli satu materi
    calculator.py          memeriksa hitungan saat model ahli menulis
  models/
    router_dense.keras        model kata
    router_char_dense.keras   model huruf
    expert_<materi>.keras     model ahli satu materi (persamaan linear: expert_linear_equations_v3.keras)
  pickle/
    router_tfidf.pkl          kosakata + bobot IDF TF-IDF kata + daftar materi
    router_char_tfidf.pkl     kosakata + bobot IDF TF-IDF huruf
    expert_<materi>_tokenizer.pkl  tokenizer huruf satu model ahli
src/saturu/                kode aplikasi (sedang dikerjakan)
pyproject.toml, uv.lock    dependency Python (uv)
```

Layer TF-IDF disimpan di file pickle, bukan di dalam file `.keras`, karena Keras 3 tidak bisa memuat ulang `TextVectorization` mode `tf_idf` dengan n-gram. Notebook (bagian 7) menunjukkan cara membangunnya kembali.

## Cara menjalankan

```bash
git clone https://github.com/ahmadAndika2011/saturu.git
cd saturu
uv sync
```

Buka `ai/ipynb/router_training.ipynb` dan jalankan cell dari atas. Bagian 5 dan 6 melatih model; bagian 7 memuat model yang sudah disimpan dan membandingkannya.

Untuk melatih model ahli, buka notebook materinya (misalnya `ai/ipynb/linear_inequalities.ipynb`) lalu pilih **Run All**. `<materi>` adalah `linear_equations`, `linear_inequalities`, `systems_of_equations`, `slope_and_lines`, atau `functions`. Jalankan satu notebook dalam satu waktu dan matikan kernelnya sebelum lanjut, karena memori 8 GB di Jetson dipakai bersama oleh CPU dan GPU.

Di Jetson (aarch64), TensorFlow dari PyPI tidak mendukung GPU, jadi `pyproject.toml` tidak memasangnya di sana. Pasang wheel TensorFlow khusus JetPack, lalu pakai `uv sync --inexact` supaya wheel itu tidak terhapus.

TODO: perintah untuk menjalankan aplikasi

## Pengungkapan karya sebelumnya

Sebelum Cosmo Hacks, saya membuat project terpisah (repository privat `sat-explain-ai-mode`, dimulai 2026-12-10): model untuk soal SAT Math pilihan ganda, dengan dataset 50.000 soal, LSTM dan Transformer kecil, serta halaman chat web.

Tidak ada isi repository ini yang disalin dari project itu. Semua yang ada di sini dibuat selama hackathon (mulai 2026-12-19):

- dataset router (`master-data-v3.csv`) dan set ujian (`ujian/`)
- fungsi cleaning, model router kata dan huruf, serta ensemble-nya
- dataset, set ujian, notebook, dan kalkulator model ahli untuk empat materi Aljabar dan Fungsi; dataset, ujian, dan notebook Persamaan kuadrat
- TODO: model ahli lainnya dan aplikasi

## Pengungkapan penggunaan AI

Saya memakai Claude (Anthropic) sebagai asisten selama hackathon:

- **Data**: Claude membuat dataset router (`master-data-v3.csv`) dari template soal, dan menulis set soal ujian. Claude juga membuat dataset model ahli untuk empat materi Aljabar dan Fungsi, ujiannya di `ai/datasets/ujian/`, serta ujian Persamaan kuadrat (`ujian_quadratics.csv`). File training Persamaan kuadrat (`quadratics.csv`) saya tambahkan sendiri. TODO: sebutkan alat yang dipakai untuk membuatnya.
- **Kode**: Claude menjelaskan setiap langkah dan menyarankan kode, yang saya tulis dan jalankan sendiri di notebook. Untuk model ahli, saya membangun notebook `linear_equations` langkah demi langkah dengan panduan Claude; lalu Claude merapikannya, membuat notebook materi lainnya dari notebook itu, dan menulis `calculator.py`. Claude juga membantu merapikan repository ini dan menulis README ini.
- **Model**: semua model saya latih sendiri, dari nol, di Jetson milik saya. Saturu tidak memakai API AI atau model pretrained apa pun.

## Lisensi

TODO
