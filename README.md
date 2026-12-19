# Trust & Sons (TNS Store): Capstone Data Science Asah 2026

Repositori ini berisi alur pengolahan data, analisis eksploratif, dan prototipe dasbor analitik untuk UMKM pakaian **Trust & Sons (TNS Store)**. Fokus pengerjaan dibagi ke dua jalur: analisis permintaan serta status pengambilan per batch untuk membantu perencanaan produksi, dan penyiapan dataset ukuran tubuh guna mendukung fitur rekomendasi ukuran kemeja S–XL di web toko.

## Ringkasan Masalah UMKM dan Peran Data

TNS Store masih mencatat pemesanan (*booking*) dan ketersediaan stok secara manual per batch produksi di lembar terpisah. Pencatatan yang belum terpusat menyulitkan toko melihat porsi permintaan tiap ukuran secara agregat, memantau ukuran mana yang sering tertahan belum diambil, serta membagi kuota produksi antarukuran dan warna pada batch berikutnya. Di sisi pembeli, belum adanya panduan berbasis tinggi dan berat badan membuat pelanggan sulit memilih ukuran S, M, L, atau XL secara konsisten.

Data internal pemesanan dipakai untuk membaca komposisi permintaan per ukuran dan rasio pesanan yang belum diambil antarbatch. Dataset ukuran publik beserta *size chart* toko dipakai untuk memetakan hubungan ukuran tubuh dengan label S–XL, menetapkan batas target akurasi yang realistis, dan menyediakan panduan ukuran yang siap dipakai oleh fitur rekomendasi.

## Pertanyaan Bisnis

### Pertanyaan 1: Pemesanan dan Pengambilan per Batch

- **1.1** Ukuran kemeja apa yang paling banyak dipesan pada seluruh batch booking TNS Store (Batch 1–4), dan berapa selisih persentasenya dibanding ukuran terbanyak kedua, sebagai dasar menentukan porsi produksi batch berikutnya?
- **1.2** Khusus pada Batch 1–3 yang mencatat status pengambilan, ukuran mana yang paling sering belum diambil dan berapa persentasenya dari total booking ukuran tersebut, agar toko dapat mengantisipasi stok tertahan sebelum membuka batch baru?

### Pertanyaan 2: Dataset Ukuran dan Rekomendasi S–XL

- **2.1** Bagaimana perubahan nilai tengah tinggi dan berat badan dari ukuran S ke XL, dan di antara tinggi badan, berat badan, BMI, serta usia, fitur mana yang paling kuat korelasi Spearman-nya terhadap urutan ukuran S–XL pada `data/processed/dataset_ukuran_tns.csv` (88.157 baris) sebelum model dilatih?
- **2.2** Berapa persen baris pada `data/processed/dataset_ukuran_tns.csv` yang memiliki pasangan tinggi dan berat badan identik tetapi label ukurannya berbeda, dan berapa batas atas akurasi yang bisa dicapai apabila setiap pasangan tinggi dan berat hanya diberi satu rekomendasi ukuran?

## Struktur Repositori

```text
trustnsons-data-science/
├── api/
│   ├── __init__.py
│   ├── analytics.py          # Mesin perhitungan analitik penjualan per batch (Pandas)
│   └── main.py               # FastAPI server: /health & POST /v1/dashboard/batch-analytics
├── dashboard/
│   └── app.py                # Prototipe Streamlit lokal (CSV)
├── data/
│   ├── processed/
│   │   ├── dataset_ukuran_tns.csv
│   │   └── size_chart_tns.csv
│   └── raw/
│       └── final_test.csv
├── notebooks/
│   ├── persiapan_dataset.ipynb
│   ├── eda_dataset_ukuran.ipynb
│   ├── analisis_booking_tns.ipynb
│   └── evaluasi_model_ukuran.ipynb
├── tests/
│   └── test_analytics.py
├── .env.example
├── .gitignore
├── modal_app.py              # Deploy serverless FastAPI ke Modal
├── requirements.txt
└── README.md
```

Pengaturan `.gitignore` mengecualikan seluruh data internal dan berkas sensitif agar tidak ikut terunggah ke GitHub, termasuk data booking/penjualan mentah dan olahan per transaksi (`/data/raw/*sales*.csv`, `*booking*.csv`, `*penjualan*.csv`, `*stok*.csv`, `*tns*.csv`, serta file olahan transaksi di `/data/processed/`), berkas Excel (`*.xlsx`, `*.xls`), `.env`, `.env.*`, `.streamlit/secrets.toml`, `.venv/`, `__pycache__/`, dan `.ipynb_checkpoints/`. Analisis data booking dijalankan secara lokal melalui `notebooks/analisis_booking_tns.ipynb`.

## Sumber Data, Privasi, dan Keterbatasan

### 1. Dataset Publik Ukuran (*Clothes Size Prediction*)

Dataset `data/raw/final_test.csv` berasal dari Kaggle (*Clothes Size Prediction*, `tourist55`) dengan 119.734 baris awal. Melalui `notebooks/persiapan_dataset.ipynb`, data dibersihkan dengan menyaring rentang domain (`height` 140–210 cm, `weight` 35–150 kg, `age` 15–60 tahun), membuang baris tanpa tinggi atau berat, menghitung `bmi`, membuang 2 baris dengan `bmi < 13`, menghapus ukuran `XXS` dan `XXXL`, serta menggabungkan 69 baris `XXL` ke `XL`. Hasil akhirnya adalah 88.157 baris di `data/processed/dataset_ukuran_tns.csv`.

Keterbatasan utama yang ditemukan pada dataset ini:

- Sebanyak 70.500 baris (79,97%) adalah duplikat persis karena tidak ada ID responden. Baris duplikat tetap dipertahankan karena mencerminkan sebaran frekuensi kombinasi ukuran tubuh yang muncul di data.
- Sebanyak 442 dari 613 pasangan tinggi dan berat badan (mencakup 87.756 baris atau 99,55% data) muncul dengan lebih dari satu label ukuran.
- Karena tingginya tumpang tindih label tersebut, batas atas akurasi model yang hanya memakai input tinggi dan berat badan adalah 53,77%.
- Standar ukuran pada dataset publik berasal dari konteks ritel luar negeri sehingga tidak otomatis identik dengan potongan (*cutting*) kemeja TNS Store.

### 2. Size Chart TNS Store (`data/processed/size_chart_tns.csv`)

Tabel acuan dimensi kemeja S–XL di `data/processed/size_chart_tns.csv` diambil dari spesifikasi *Fortis Waffle Shirt* pada Batch 4. Apabila produk atau batch lain memiliki pola potongan yang berbeda, halaman web perlu menampilkan tabel dimensi yang sesuai dengan produk atau batch aktif.

### 3. Data Primer Booking TNS Store

Data operasional toko (dianalisis di `notebooks/analisis_booking_tns.ipynb`) terbagi menjadi catatan booking Batch 1–3 sebanyak 73 baris (memiliki status pengambilan: 55 sudah diambil, 18 belum diambil) dan catatan stok Batch 4 sebanyak 29 baris (9 baris dipesan dan 20 baris berstatus `READY`, tanpa kolom status pengambilan sehingga dikecualikan dari analisis Pertanyaan 1.2).

Aturan privasi dan penggunaan data mitra:

- Data booking atau penjualan asli hanya dipakai sebagai referensi internal dan tidak boleh disebarluaskan atau diunggah ke repositori publik.
- Kolom nama pelanggan (`customer_name` / `NAMA`) wajib dibuang atau diganti menjadi pengenal anonim (misalnya `CUST-001`) sebelum disimpan ke tabel olahan atau dicetak pada output notebook maupun dokumentasi.
- Penggabungan data lintas Batch 1–4 pada tahap analisis berikutnya perlu memperhatikan konfirmasi mitra mengenai apakah *size chart* dan potongan antar-batch seragam atau berbeda.

### 4. Data Dummy

Data buatan hanya boleh digunakan untuk keperluan pengujian atau demo antarmuka dasbor dengan penanda eksplisit `sumber_data = "dummy"`. Data dummy tidak boleh dicampur ke analisis bisnis atau dipakai menarik kesimpulan produksi.

## Kamus Data (*Data Dictionary*)

### 1. `data/processed/dataset_ukuran_tns.csv` (88.157 baris x 6 kolom)

| Kolom | Tipe | Satuan | Rentang / Nilai Unik | Kosong | Keterangan |
| :--- | :--- | :--- | :--- | :--- | :--- |
| `height` | `float64` | cm | 142,24 – 193,04 | 0 | Tinggi badan dalam sentimeter; nilai di luar 140–210 cm atau kosong pada data mentah sudah dibuang. |
| `weight` | `float64` | kg | 39,0 – 113,0 | 0 | Berat badan dalam kilogram; nilai di luar 35–150 kg atau kosong pada data mentah sudah dibuang. |
| `age` | `float64` | tahun | 15,0 – 60,0 | 794 | Usia dalam tahun; nilai di luar 15–60 tahun dijadikan kosong (`NaN`) dan sengaja tidak diimputasi sebelum *train/test split*. |
| `bmi` | `float64` | kg/m² | 14,65 – 44,13 | 0 | Indeks massa tubuh, dihitung dengan `weight / (height / 100) ** 2`; baris dengan `bmi < 13` telah dibuang. |
| `size` | `str` | - | `S`, `M`, `L`, `XL`, `XXL` (5 nilai) | 0 | Label ukuran asli sebelum penggabungan (`XXS` dan `XXXL` sudah dibuang). |
| `size_tns` | `str` | - | `S`, `M`, `L`, `XL` (4 nilai) | 0 | Target ukuran TNS Store; sebanyak 69 baris `XXL` digabung ke kelas `XL`. |

### 2. `data/processed/size_chart_tns.csv` (4 baris x 3 kolom)

| Kolom | Tipe | Satuan | Nilai | Keterangan |
| :--- | :--- | :--- | :--- | :--- |
| `size` | `str` | - | `S`, `M`, `L`, `XL` | Label ukuran kemeja TNS Store. |
| `panjang_(cm)` | `int64` | cm | 64, 66, 68, 70 | Panjang baju untuk masing-masing ukuran S, M, L, XL. |
| `lebar_dada_(cm)` | `int64` | cm | 52, 54, 56, 58 | Lebar dada untuk masing-masing ukuran S, M, L, XL. |

### 3. Kontrak Skema Data Penjualan / Booking (Dasbor & Integrasi Web)

Skema berikut menjadi acuan untuk berkas CSV maupun kueri basis data yang dibaca oleh `dashboard/app.py`:

| Kolom | Tipe | Wajib | Nilai / Contoh | Keterangan |
| :--- | :--- | :--- | :--- | :--- |
| `order_id` | `str` | Ya | `ORD-001` | Pengenal unik baris pesanan. |
| `batch` | `str` | Ya | `Batch 1`, `Batch 2`, `Batch 3`, `Batch 4` | Nama periode batch produksi; angka batch diekstrak otomatis untuk pengurutan tren. |
| `customer_name` | `str` | Ya* | `CUST-001` | Pengenal pelanggan untuk menghitung jumlah pembeli unik. Wajib memakai ID anonim (jangan gunakan nama asli pelanggan di file olahan, repositori, atau output publik). |
| `size` | `str` | Ya | `S`, `M`, `L`, `XL` | Ukuran yang dipesan. |
| `color` | `str` | Ya | `Hitam`, `Navy`, `Unknown` | Warna produk; nilai `Unknown` menandakan warna tidak tercatat (misalnya pada Batch 1). |
| `quantity` | `int64` | Ya | `1`, `2`, dst. | Jumlah unit yang dipesan (pcs). |
| `unit_price` | `int64` / `float64` | Ya | `135000` | Harga satuan per pcs (Rupiah). |
| `total_price` | `int64` / `float64` | Ya | `135000` | Total nilai transaksi baris tersebut (Rupiah). |
| `status` | `str` | Opsional | `Diambil`, `Belum Diambil` | Mengaktifkan grafik rasio belum diambil per ukuran (BQ 1.2) pada `dashboard/app.py`. |
| `sumber_data` | `str` | Opsional | `asli`, `dummy` | Penanda asal data; gunakan `"dummy"` saat menampilkan demo/pengujian di lingkungan non-internal. |

## Ringkasan Temuan Utama EDA Dataset Ukuran

Berdasarkan hasil eksekusi `notebooks/eda_dataset_ukuran.ipynb` pada 88.157 baris `data/processed/dataset_ukuran_tns.csv`:

- **Sebaran ukuran `size_tns`:** `M` sebanyak 29.631 baris (33,61%), `S` sebanyak 21.870 baris (24,81%), `XL` sebanyak 19.130 baris (21,70%, terdiri dari 19.061 `XL` asli dan 69 `XXL` atau 0,36%), dan `L` sebanyak 17.526 baris (19,88%). Rasio kelas terbanyak terhadap kelas paling sedikit adalah 1,69:1.
- **Korelasi Spearman terhadap urutan ukuran S–XL:** `weight` memiliki korelasi tertinggi (0,698), diikuti `bmi` (0,549), `height` (0,213), dan `age` (0,103).
- **Perubahan nilai tengah (median) dari S ke XL:**
  - Berat badan naik bertahap: 54 kg (`S`) -> 58 kg (`M`) -> 62 kg (`L`) -> 65 kg (`XL`), naik 11 kg dari ujung ke ujung.
  - Tinggi badan naik tipis lalu mendatar: 162,56 cm (`S`) -> 165,10 cm (`M`) -> 167,64 cm (`L`) -> 167,64 cm (`XL`), dengan simpangan baku per kelas 6,20–6,59 cm.
  - BMI naik di tiap ukuran: 20,06 (`S`) -> 21,19 (`M`) -> 22,38 (`L`) -> 23,13 kg/m² (`XL`).
  - Usia hampir sama di seluruh ukuran: 31 tahun (`S`) -> 32 tahun (`M`) -> 32 tahun (`L`) -> 33 tahun (`XL`).
- **Duplikat, konflik label, dan batas akurasi:** Terdapat 70.500 baris duplikat (79,97%) dan 1.605 kombinasi unik `(height, weight, size_tns)`. Sebanyak 442 dari 613 pasangan `(height, weight)` (99,55% baris) memiliki lebih dari satu label ukuran. Dengan satu tebakan per pasangan tinggi–berat, batas atas akurasi adalah 53,77%, sementara akurasi dasar jika selalu menebak `M` adalah 33,61% (ruang peningkatan 20,16 poin persentase).

## Cara Penggunaan Data, Evaluasi Model, dan Dasbor

### 1. Pembagian Data Anti-Leakage & Evaluasi Pengaruh Feature Engineering

Karena 79,97% baris pada `dataset_ukuran_tns.csv` adalah duplikat persis tanpa ID responden, pembagian data latih/uji **harus dilakukan per grup unik `(height, weight)`** (bukan `train_test_split` acak per baris) agar pasangan tinggi–berat yang identik tidak bocor antara data latih dan uji. Seluruh imputasi median `age` dan standardisasi juga dipasang **hanya pada data latih**:

```python
import pandas as pd
from sklearn.impute import SimpleImputer
from sklearn.linear_model import LogisticRegression
from sklearn.model_selection import GroupShuffleSplit
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import StandardScaler

size_df = pd.read_csv("data/processed/dataset_ukuran_tns.csv")
size_chart = pd.read_csv("data/processed/size_chart_tns.csv")

features = ["height", "weight", "age", "bmi"]
X = size_df[features]
y = size_df["size_tns"]
groups = size_df["height"].astype(str) + "|" + size_df["weight"].astype(str)

splitter = GroupShuffleSplit(n_splits=1, test_size=0.2, random_state=42)
train_idx, test_idx = next(splitter.split(X, y, groups=groups))
X_train, X_test = X.iloc[train_idx], X.iloc[test_idx]
y_train, y_test = y.iloc[train_idx], y.iloc[test_idx]

model = Pipeline([
    ("imputer", SimpleImputer(strategy="median")),
    ("scaler", StandardScaler()),
    ("clf", LogisticRegression(max_iter=500, class_weight="balanced")),
])
```

Hasil eksperimen klasifikasi dan pengaruh *feature engineering* pada `notebooks/evaluasi_model_ukuran.ipynb` (490 grup latih / 123 grup uji, **0 pasangan bocor**):

| Eksperimen Fitur | Model | Accuracy | Macro F1 | Top-2 Hit |
| :--- | :--- | :---: | :---: | :---: |
| **Set A:** Baseline (`height`, `weight`) | Multinomial Logistic Regression | 53,89% | 44,82% | 84,44% |
| **Set A:** Baseline (`height`, `weight`) | Gaussian Naive Bayes | 49,59% | 42,64% | 82,87% |
| **Set B:** +FE (`bmi`, `age`, `weight/height`) | Multinomial Logistic Regression | 55,18% | 51,13% | 85,02% |
| **Set B:** +FE (`bmi`, `age`, `weight/height`) | Gaussian Naive Bayes | 54,07% | 52,69% | 84,68% |
| **Set C:** +FE Polinomial & Interaksi | Multinomial Logistic Regression | 55,09% | 51,08% | 84,99% |
| **Set D:** +Dimensi Baju (`lebar_dada_cm`, `panjang_baju_cm`, rasio, selisih XL dari `size_chart_tns.csv`) | Multinomial Logistic Regression | **82,33%** | **80,10%** | **99,00%** |
| **Set D:** +Dimensi Baju (`lebar_dada_cm`, `panjang_baju_cm`, rasio, selisih XL dari `size_chart_tns.csv`) | Gaussian Naive Bayes | 81,55% | 80,06% | 99,10% |

Ringkasan temuan evaluasi:

- Penambahan fitur turunan tubuh (`bmi`, `age`, `weight/height`) menaikkan Macro F1 Logistic Regression sebesar **+6,31 poin** (44,82% → 51,13%), tetapi fitur polinomial tidak menambah performa lagi karena batas alami konflik label data publik.
- Penambahan fitur domain dimensi kemeja (`lebar_dada_cm`, `panjang_baju_cm`) sesuai masukan Mentoring Advisor melonjakkan Akurasi menjadi **82,33%** dan Macro F1 **80,10%** (Top-2 Hit **99,00%**). Hasil ini dipakai bersama tim AI pada layanan produksi `trustnsons-ai-service` (lihat `trustnsons-ai-service/docs/model-rekomendasi-ukuran.md`, mencapai Akurasi 84,7% dengan `class_weight="balanced"`).

### 2. API Dashboard Data Science ke Fullstack (`api/main.py` & `api/analytics.py`)

Seluruh perhitungan analitik dashboard admin dan peringkat produk terlaris dikerjakan oleh modul Pandas di `api/analytics.py` dan diekspos melalui FastAPI di `api/main.py` (dokumentasi interaktif Swagger tersedia di `/docs`):

- `GET /health` — cek status layanan dan versi Pandas (tanpa token).
- `POST /v1/dashboard/batch-analytics` — dipanggil secara *server-to-server* oleh `trustnsons-backend` (`GET /api/v1/orders/dashboard`) menggunakan header `X-API-Key: <DS_API_KEY>`. Mendukung mode **`period_mode="batch"`** maupun **`period_mode="month"`**, filter `batch`/`month`/`sizes`/`colors`, KPI + delta antar periode, distribusi ukuran, rasio pesanan belum lunas, preferensi warna, kombinasi varian terendah, heatmap ukuran × warna, serta tren per batch dan per bulan.
- `POST /v1/dashboard/best-sellers` — dipanggil oleh `trustnsons-backend` (`GET /api/v1/products/best-sellers`) untuk menghitung peringkat produk **"Terlaris Bulan Ini"** secara otomatis berdasarkan penjualan bulan berjalan (dengan fallback penjualan keseluruhan lalu produk aktif berstok) untuk ditampilkan di halaman depan toko.

Menjalankan API secara lokal:

```bash
cp .env.example .env   # isi DS_API_KEY sama dengan di trustnsons-backend
uvicorn api.main:app --reload --port 8001
```

Menjalankan unit test:

```bash
python -m unittest discover -s tests -v
```

Deploy ke Modal:

```bash
modal deploy modal_app.py
```

### 3. Prototipe Dasbor Streamlit Lokal (`dashboard/app.py`)

Berkas `dashboard/app.py` tetap tersedia sebagai prototipe analitik berbasis Streamlit untuk pembacaan CSV lokal atau unggahan file `.csv` langsung melalui bilah samping (*sidebar*).

## Cara Menjalankan Proyek di Lokal

1. Aktifkan *virtual environment* dan pasang seluruh dependensi:

   ```bash
   python -m venv .venv
   source .venv/bin/activate
   pip install -r requirements.txt
   ```

2. Pastikan `data/raw/final_test.csv` tersedia, lalu jalankan notebook secara berurutan menggunakan kernel `.venv`:
   - `notebooks/persiapan_dataset.ipynb` (menghasilkan `data/processed/dataset_ukuran_tns.csv` dan `data/processed/size_chart_tns.csv`).
   - `notebooks/eda_dataset_ukuran.ipynb` (eksplorasi statistik dan validasi batas akurasi).
   - `notebooks/analisis_booking_tns.ipynb` (analisis pemesanan dan status pengambilan per batch menggunakan data internal lokal yang dikecualikan oleh `.gitignore`).
   - `notebooks/evaluasi_model_ukuran.ipynb` (pembagian data *group split* anti-leakage, pelatihan model klasifikasi, dan evaluasi pengaruh *feature engineering*).

3. Jalankan dasbor Streamlit secara lokal:

   ```bash
   streamlit run dashboard/app.py
   ```