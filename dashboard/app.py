from pathlib import Path

import streamlit as st
import pandas as pd
import plotly.express as px

SALES_DATA_DIR = Path(__file__).resolve().parents[1] / "data" / "raw"

# ==========================================
# 1. KONFIGURASI HALAMAN
# ==========================================
st.set_page_config(
    page_title="TrustnSons | Sales Dashboard per Batch",
    page_icon="👕",
    layout="wide"
)

# ==========================================
# 2. FUNGSI LOAD & PREPARASI DATA
# ==========================================
@st.cache_data
def load_data(uploaded_file=None):
    if uploaded_file is not None:
        df = pd.read_csv(uploaded_file)
    else:
        default_files = [
            "trustnsons_sales_batch_1_to_3.csv",
            "trustnsons_sales_batch_1_to_3_2.csv"
        ]
        file_found = None
        for filename in default_files:
            candidate = SALES_DATA_DIR / filename
            if candidate.is_file():
                file_found = candidate
                break
        if file_found is None:
            return None
        df = pd.read_csv(file_found)

    df["quantity"] = pd.to_numeric(df["quantity"], errors="coerce").fillna(0).astype(int)
    df["unit_price"] = pd.to_numeric(df["unit_price"], errors="coerce").fillna(0)
    df["total_price"] = pd.to_numeric(df["total_price"], errors="coerce").fillna(0)
    df["batch_num"] = df["batch"].astype(str).str.extract(r"(\d+)").astype(float).fillna(0)
    return df

def format_rupiah(value):
    return f"Rp {value:,.0f}".replace(",", ".")

# ==========================================
# 3. SIDEBAR: UPLOAD & FILTER
# ==========================================
st.sidebar.title("👕 TrustnSons Analytics")
st.sidebar.caption("Dashboard Penjualan Berbasis Batch")

st.sidebar.header("📂 Sumber Data")
uploaded_file = st.sidebar.file_uploader(
    "Upload CSV Penjualan Terbaru",
    type=["csv"],
    help="Upload CSV baru setelah 1 batch selesai. Tambahkan kolom 'status' (Diambil / Belum Diambil) untuk mengaktifkan analisis 1.2."
)

df = load_data(uploaded_file)

if df is None:
    st.warning(
        "File CSV default (`trustnsons_sales_batch_1_to_3.csv`) tidak ditemukan. "
        "Letakkan file CSV di `data/raw/` atau unggah lewat sidebar."
    )
    st.stop()

batches_sorted = (
    df[["batch", "batch_num"]]
    .drop_duplicates()
    .sort_values("batch_num")["batch"]
    .tolist()
)

st.sidebar.header("🔍 Filter Periode & Produk")
selected_batch = st.sidebar.selectbox(
    "Pilih Periode Batch",
    options=["Semua Batch"] + batches_sorted
)

size_order = ["XS", "S", "M", "L", "XL", "XXL", "XXXL"]
available_sizes = sorted(
    df["size"].dropna().unique().tolist(),
    key=lambda x: size_order.index(x) if x in size_order else 99
)
selected_sizes = st.sidebar.multiselect(
    "Filter Ukuran (Size)",
    options=available_sizes,
    default=available_sizes
)

available_colors = sorted(df["color"].dropna().unique().tolist())
selected_colors = st.sidebar.multiselect(
    "Filter Warna",
    options=available_colors,
    default=available_colors
)

filtered_df = df[
    (df["size"].isin(selected_sizes)) &
    (df["color"].isin(selected_colors))
]
if selected_batch != "Semua Batch":
    filtered_df = filtered_df[filtered_df["batch"] == selected_batch]

# ==========================================
# 4. HEADER & KPI CARDS
# ==========================================
st.title("📊 TrustnSons — Sales Dashboard per Batch")
st.markdown(f"**Periode Aktif:** `{selected_batch}` | **Total Batch Terdata:** `{len(batches_sorted)} Batch`")
st.divider()

if filtered_df.empty:
    st.info("Tidak ada data yang cocok dengan filter yang dipilih.")
    st.stop()

total_revenue = filtered_df["total_price"].sum()
total_pcs = filtered_df["quantity"].sum()
unique_customers = filtered_df["customer_name"].nunique()
avg_price = (total_revenue / total_pcs) if total_pcs > 0 else 0

rev_delta = None
pcs_delta = None
if selected_batch != "Semua Batch":
    curr_idx = batches_sorted.index(selected_batch)
    if curr_idx > 0:
        prev_batch_name = batches_sorted[curr_idx - 1]
        prev_df = df[
            (df["batch"] == prev_batch_name) &
            (df["size"].isin(selected_sizes)) &
            (df["color"].isin(selected_colors))
        ]
        diff_rev = total_revenue - prev_df["total_price"].sum()
        diff_pcs = total_pcs - prev_df["quantity"].sum()
        rev_delta = f"{format_rupiah(diff_rev)} vs {prev_batch_name}"
        pcs_delta = f"{diff_pcs:+d} pcs vs {prev_batch_name}"

col1, col2, col3, col4 = st.columns(4)
col1.metric("💰 Total Pendapatan", format_rupiah(total_revenue), delta=rev_delta)
col2.metric("📦 Total Terjual", f"{total_pcs:,} pcs", delta=pcs_delta)
col3.metric("👥 Pembeli Unik", f"{unique_customers:,} orang")
col4.metric("🏷️ Rata-rata Harga / Pcs", format_rupiah(avg_price))

st.divider()

# ==========================================
# 5. BAGIAN 1: ANALISIS UKURAN & PENGAMBILAN (PERTANYAAN 1.1 & 1.2)
# ==========================================
st.header("1️⃣ Pola Pemesanan & Pengambilan per Ukuran")

# --- 1.1 Ukuran Paling Banyak Dipesan & Selisih % vs Urutan Kedua ---
size_dist = (
    filtered_df.groupby("size", as_index=False)["quantity"]
    .sum()
)
size_dist["pct"] = (size_dist["quantity"] / size_dist["quantity"].sum() * 100).round(1)
size_ranked = size_dist.sort_values("quantity", ascending=False).reset_index(drop=True)

top1_size = size_ranked.loc[0, "size"]
top1_qty = int(size_ranked.loc[0, "quantity"])
top1_pct = size_ranked.loc[0, "pct"]

if len(size_ranked) >= 2:
    top2_size = size_ranked.loc[1, "size"]
    top2_qty = int(size_ranked.loc[1, "quantity"])
    top2_pct = size_ranked.loc[1, "pct"]
    gap_pct = round(top1_pct - top2_pct, 1)
    insight_1_1 = (
        f"**[BQ 1.1] Ukuran Terlaris:** **{top1_size}** ({top1_qty} pcs / **{top1_pct}%**), "
        f"unggul **{gap_pct} poin persen** dari urutan kedua yaitu **{top2_size}** ({top2_qty} pcs / {top2_pct}%)."
    )
else:
    insight_1_1 = f"**[BQ 1.1] Ukuran Terlaris:** **{top1_size}** ({top1_qty} pcs / **{top1_pct}%**)."

st.success(insight_1_1)

c1, c2 = st.columns(2)
with c1:
    size_plot_df = size_dist.copy()
    size_plot_df["size_order"] = size_plot_df["size"].apply(
        lambda x: size_order.index(x) if x in size_order else 99
    )
    size_plot_df = size_plot_df.sort_values("size_order")
    size_plot_df["label"] = size_plot_df.apply(lambda r: f"{int(r['quantity'])} pcs ({r['pct']}%)", axis=1)

    fig_size = px.bar(
        size_plot_df,
        x="size",
        y="quantity",
        text="label",
        title=f"Distribusi Pemesanan per Ukuran ({selected_batch})",
        labels={"size": "Ukuran", "quantity": "Jumlah Dipesan (pcs)"},
        color="quantity",
        color_continuous_scale="Blues"
    )
    fig_size.update_layout(coloraxis_showscale=False)
    fig_size.update_traces(textposition="outside")
    st.plotly_chart(fig_size, use_container_width=True)

with c2:
    # --- 1.2 Ukuran Paling Sering Belum Diambil ---
    if "status" in filtered_df.columns:
        status_norm = filtered_df["status"].astype(str).str.strip().str.lower()
        unpicked_mask = status_norm.isin(["belum diambil", "unpicked", "booked", "pending", "belum"])
        pickup_df = filtered_df.assign(is_unpicked=unpicked_mask)
        pickup_summary = (
            pickup_df.groupby("size", as_index=False)
            .agg(
                total_booking=("quantity", "sum"),
                belum_diambil=("quantity", lambda s: s[pickup_df.loc[s.index, "is_unpicked"]].sum())
            )
        )
        pickup_summary["pct_belum_diambil"] = (
            pickup_summary["belum_diambil"] / pickup_summary["total_booking"] * 100
        ).round(1)
        pickup_summary = pickup_summary.sort_values("pct_belum_diambil", ascending=False)

        fig_unpicked = px.bar(
            pickup_summary,
            x="size",
            y="pct_belum_diambil",
            text=pickup_summary.apply(
                lambda r: f"{r['pct_belum_diambil']}% ({int(r['belum_diambil'])}/{int(r['total_booking'])})", axis=1
            ),
            title=f"Persentase Belum Diambil per Ukuran ({selected_batch})",
            labels={"size": "Ukuran", "pct_belum_diambil": "% Belum Diambil"},
            color="pct_belum_diambil",
            color_continuous_scale="Reds"
        )
        fig_unpicked.update_layout(coloraxis_showscale=False)
        st.plotly_chart(fig_unpicked, use_container_width=True)
    else:
        st.info(
            "**[BQ 1.2] Rasio Pengambilan Belum Tersedia di CSV Saat Ini**\n\n"
            "Dataset saat ini hanya memuat pesanan yang sudah dicentang/selesai. "
            "Untuk mengaktifkan grafik **% Belum Diambil per Ukuran**, tambahkan kolom `status` "
            "(isi: `Diambil` atau `Belum Diambil`) pada file CSV atau skema database dari tim Fullstack."
        )

st.divider()

# ==========================================
# 6. BAGIAN 2: PREFERENSI WARNA & KOMBINASI STOK (PERTANYAAN 2.1 & 2.2)
# ==========================================
st.header("2️⃣ Preferensi Warna & Kombinasi Ukuran–Warna")

color_dist = (
    filtered_df.groupby("color", as_index=False)["quantity"]
    .sum()
    .sort_values("quantity", ascending=False)
    .reset_index(drop=True)
)
color_dist["pct"] = (color_dist["quantity"] / color_dist["quantity"].sum() * 100).round(1)

valid_colors = color_dist[color_dist["color"].str.lower() != "unknown"].reset_index(drop=True)
if not valid_colors.empty:
    top_color = valid_colors.loc[0, "color"]
    top_color_qty = int(valid_colors.loc[0, "quantity"])
    top_color_pct = valid_colors.loc[0, "pct"]
    st.success(
        f"**[BQ 2.1] Warna Paling Diminati:** **{top_color}** dengan kontribusi "
        f"**{top_color_pct}%** ({top_color_qty} pcs dari total {total_pcs} pcs pada periode ini)."
    )
else:
    st.info("**[BQ 2.1]** Data warna pada periode ini seluruhnya berlabel `Unknown` (contoh: Batch 1 belum mencatat warna).")

# --- 2.2 Kombinasi Warna & Ukuran dengan Penjualan Terendah ---
combo_df = (
    filtered_df[filtered_df["color"].str.lower() != "unknown"]
    .groupby(["size", "color"], as_index=False)["quantity"]
    .sum()
    .sort_values(["quantity", "size"], ascending=[True, True])
    .reset_index(drop=True)
)

if not combo_df.empty:
    min_qty = combo_df["quantity"].min()
    lowest_combos = combo_df[combo_df["quantity"] == min_qty]
    lowest_list = ", ".join(
        [f"**{r['size']} - {r['color']}**" for _, r in lowest_combos.head(5).iterrows()]
    )
    st.warning(
        f"**[BQ 2.2] Kombinasi Penjualan Terendah ({int(min_qty)} pcs):** {lowest_list}. "
        f"Pertimbangkan untuk membatasi stok awal variasi ini pada batch berikutnya."
    )

c3, c4 = st.columns(2)
with c3:
    fig_color = px.pie(
        color_dist,
        names="color",
        values="quantity",
        hole=0.45,
        title=f"Kontribusi Penjualan Berdasarkan Warna ({selected_batch})",
        color_discrete_sequence=px.colors.qualitative.Pastel
    )
    fig_color.update_traces(textinfo="percent+label+value")
    st.plotly_chart(fig_color, use_container_width=True)

with c4:
    pivot_size_color = filtered_df.pivot_table(
        index="size",
        columns="color",
        values="quantity",
        aggfunc="sum",
        fill_value=0
    )
    ordered_idx = [s for s in size_order if s in pivot_size_color.index] + [
        s for s in pivot_size_color.index if s not in size_order
    ]
    pivot_size_color = pivot_size_color.loc[ordered_idx]

    fig_heat = px.imshow(
        pivot_size_color,
        text_auto=True,
        aspect="auto",
        color_continuous_scale="YlGnBu",
        labels=dict(x="Warna", y="Ukuran", color="Pcs Terjual"),
        title=f"Heatmap Kombinasi Ukuran vs Warna ({selected_batch})"
    )
    st.plotly_chart(fig_heat, use_container_width=True)

# ==========================================
# 7. TREN ANTAR BATCH & DATA DETAIL
# ==========================================
st.divider()
st.header("📈 Ringkasan Tren Antar Batch (Batch-over-Batch)")

batch_summary = (
    df[df["size"].isin(selected_sizes) & df["color"].isin(selected_colors)]
    .groupby(["batch", "batch_num"], as_index=False)
    .agg(
        total_pcs=("quantity", "sum"),
        total_revenue=("total_price", "sum"),
        unique_buyers=("customer_name", "nunique")
    )
    .sort_values("batch_num")
)

c5, c6 = st.columns(2)
with c5:
    fig_rev = px.bar(
        batch_summary,
        x="batch",
        y="total_revenue",
        text_auto=".3s",
        title="Total Pendapatan per Batch (Rp)",
        labels={"batch": "Batch", "total_revenue": "Pendapatan (Rp)"},
        color="batch",
        color_discrete_sequence=px.colors.qualitative.Set2
    )
    fig_rev.update_layout(showlegend=False)
    st.plotly_chart(fig_rev, use_container_width=True)

with c6:
    fig_pcs = px.line(
        batch_summary,
        x="batch",
        y="total_pcs",
        markers=True,
        text="total_pcs",
        title="Tren Jumlah Pcs Terjual per Batch",
        labels={"batch": "Batch", "total_pcs": "Jumlah Terjual (pcs)"}
    )
    fig_pcs.update_traces(textposition="top center", line=dict(width=3))
    st.plotly_chart(fig_pcs, use_container_width=True)

tab1, tab2, tab3 = st.tabs(["📋 Ringkasan per Batch", "📉 Urutan Kombinasi Terendah", "🗂️ Data Transaksi"])

with tab1:
    display_summary = batch_summary.drop(columns=["batch_num"]).copy()
    display_summary["total_revenue"] = display_summary["total_revenue"].apply(format_rupiah)
    display_summary.columns = ["Batch", "Total Terjual (pcs)", "Total Pendapatan", "Pembeli Unik"]
    st.dataframe(display_summary, use_container_width=True, hide_index=True)

with tab2:
    if not combo_df.empty:
        combo_display = combo_df.copy()
        combo_display["pct"] = (combo_display["quantity"] / total_pcs * 100).round(1)
        combo_display.columns = ["Ukuran", "Warna", "Terjual (pcs)", "Kontribusi (%)"]
        st.dataframe(combo_display, use_container_width=True, hide_index=True)
    else:
        st.info("Tidak ada kombinasi warna yang tercatat pada periode ini.")

with tab3:
    st.dataframe(
        filtered_df.drop(columns=["batch_num"]),
        use_container_width=True,
        hide_index=True
    )
    csv_export = filtered_df.drop(columns=["batch_num"]).to_csv(index=False).encode("utf-8")
    st.download_button(
        label="⬇️ Download Data Terfilter (.csv)",
        data=csv_export,
        file_name=f"trustnsons_{selected_batch.lower().replace(' ', '_')}.csv",
        mime="text/csv"
    )
