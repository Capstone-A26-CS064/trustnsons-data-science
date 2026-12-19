"""Modul perhitungan analitik penjualan per batch & per bulan berbasis Pandas.

Menjadi single source of truth bagi API Data Science (`api/main.py`) dan dapat
dipakai ulang oleh prototipe Streamlit (`dashboard/app.py`).
"""

from __future__ import annotations

import re
from datetime import datetime, timedelta, timezone
from typing import Any, Iterable

import pandas as pd

ENGINE_NAME = "trustnsons-data-science"
ENGINE_VERSION = "1.1.0"

BUSINESS_TZ = timezone(timedelta(hours=8))  # WITA (Asia/Makassar)

MONTH_NAMES_ID = {
    1: "Jan",
    2: "Feb",
    3: "Mar",
    4: "Apr",
    5: "Mei",
    6: "Jun",
    7: "Jul",
    8: "Agu",
    9: "Sep",
    10: "Okt",
    11: "Nov",
    12: "Des",
}

SIZE_ORDER = ["XS", "S", "M", "L", "XL", "XXL", "XXXL"]
SIZE_RANK = {size: idx for idx, size in enumerate(SIZE_ORDER)}

UNPICKED_STATUSES = {
    "belum diambil",
    "unpicked",
    "booked",
    "pending",
    "belum",
    "menunggu ongkir",
    "menunggu bayar",
    "waiting_payment",
}

CANCELLED_STATUSES = {"dibatalkan", "cancelled"}


def extract_batch_num(batch_name: Any) -> int:
    match = re.search(r"(\d+)", str(batch_name or ""))
    return int(match.group(1)) if match else 0


def size_order_index(size: Any) -> int:
    return SIZE_RANK.get(str(size or "").strip().upper(), 99)


def infer_color(product_name: Any = "", raw_color: Any = "") -> str:
    clean = str(raw_color or "").strip()
    if clean and clean.lower() != "unknown":
        return clean

    lower = str(product_name or "").lower()
    if "fortis" in lower or "heritage" in lower:
        return "Hitam"
    if "#white" in lower or "putih" in lower:
        return "Putih"
    if "#black" in lower or "hitam" in lower:
        return "Hitam"
    if "#navy" in lower or "navy" in lower:
        return "Navy"
    return "Unknown"


def _parse_month(created_at: Any, date_str: Any) -> tuple[str, str]:
    """Ekstrak (YYYY-MM, 'Bulan YYYY') dari created_at atau date dalam zona WITA."""
    for candidate in (created_at, date_str):
        raw = str(candidate or "").strip()
        if not raw or raw == "-":
            continue
        ts = pd.to_datetime(raw, errors="coerce", utc=True)
        if pd.notna(ts):
            local_dt = ts.to_pydatetime().astimezone(BUSINESS_TZ)
            month_key = f"{local_dt.year:04d}-{local_dt.month:02d}"
            month_label = f"{MONTH_NAMES_ID[local_dt.month]} {local_dt.year}"
            return month_key, month_label
    return "0000-00", "Tanpa Tanggal"


def _is_cancelled(order_status: Any, status: Any) -> bool:
    s1 = str(order_status or "").strip().lower()
    s2 = str(status or "").strip().lower()
    return s1 in CANCELLED_STATUSES or s2 in CANCELLED_STATUSES


def _is_unpicked(order_status: Any, status: Any) -> bool:
    s1 = str(order_status or "").strip().lower()
    s2 = str(status or "").strip().lower()
    return s1 in UNPICKED_STATUSES or s2 in UNPICKED_STATUSES


def _normalize_sales_df(rows: Iterable[dict[str, Any]]) -> pd.DataFrame:
    records: list[dict[str, Any]] = []
    for raw in rows or []:
        order_status = str(raw.get("order_status") or raw.get("status") or "").strip()
        status_field = str(raw.get("status") or raw.get("pickup_status") or "").strip()
        if _is_cancelled(order_status, status_field):
            continue

        qty_val = pd.to_numeric(raw.get("quantity", raw.get("qty", 0)), errors="coerce")
        quantity = int(qty_val) if pd.notna(qty_val) else 0
        if quantity <= 0:
            continue

        unit_val = pd.to_numeric(raw.get("unit_price", raw.get("price", 0)), errors="coerce")
        unit_price = float(unit_val) if pd.notna(unit_val) else 0.0

        total_raw = raw.get("total_price")
        total_val = pd.to_numeric(total_raw, errors="coerce") if total_raw is not None else float("nan")
        total_price = float(total_val) if pd.notna(total_val) else quantity * unit_price

        product_name = str(raw.get("product_name") or raw.get("name") or "Produk T&S").strip() or "Produk T&S"
        batch = str(raw.get("batch") or raw.get("batch_name") or "Batch 1").strip() or "Batch 1"
        size = str(raw.get("size") or "M").strip().upper() or "M"
        color = infer_color(product_name, raw.get("color", ""))

        order_code = str(raw.get("order_code") or "").strip()
        raw_order_id = raw.get("order_id")
        order_id = order_code or (str(raw_order_id).strip() if raw_order_id is not None else "-")

        created_at = str(raw.get("created_at") or "")
        date_str = str(raw.get("date") or "")
        month_key, month_label = _parse_month(created_at, date_str)

        unpicked = _is_unpicked(order_status, status_field)
        pickup_status = "Belum Diambil" if unpicked else "Diambil"

        records.append(
            {
                "order_id": order_id,
                "order_code": order_code or order_id,
                "created_at": created_at,
                "date": date_str,
                "month_key": month_key,
                "month_label": month_label,
                "customer_name": str(raw.get("customer_name") or "Pelanggan").strip() or "Pelanggan",
                "source": str(raw.get("source") or "Website").strip() or "Website",
                "order_status": order_status or pickup_status,
                "pickup_status": pickup_status,
                "is_unpicked": unpicked,
                "product_name": product_name,
                "batch": batch,
                "batch_num": extract_batch_num(batch),
                "size": size,
                "color": color,
                "quantity": quantity,
                "unit_price": round(unit_price),
                "total_price": round(total_price),
            }
        )

    columns = [
        "order_id",
        "order_code",
        "created_at",
        "date",
        "month_key",
        "month_label",
        "customer_name",
        "source",
        "order_status",
        "pickup_status",
        "is_unpicked",
        "product_name",
        "batch",
        "batch_num",
        "size",
        "color",
        "quantity",
        "unit_price",
        "total_price",
    ]
    if not records:
        return pd.DataFrame(columns=columns)
    return pd.DataFrame(records, columns=columns)


def _normalize_stocked_df(stocked_variants: Iterable[dict[str, Any]] | None) -> pd.DataFrame:
    records: list[dict[str, Any]] = []
    for raw in stocked_variants or []:
        stock_val = pd.to_numeric(raw.get("stock", 0), errors="coerce")
        stock = int(stock_val) if pd.notna(stock_val) else 0
        if stock <= 0:
            continue

        size = str(raw.get("size") or "").strip().upper()
        if not size:
            continue

        batch = str(raw.get("batch") or raw.get("batch_name") or "Batch 1").strip() or "Batch 1"
        color = infer_color(raw.get("product_name", ""), raw.get("color", ""))
        if not color or color.lower() == "unknown":
            continue

        records.append({"batch": batch, "size": size, "color": color, "stock": stock})

    if not records:
        return pd.DataFrame(columns=["batch", "size", "color", "stock"])
    return pd.DataFrame(records, columns=["batch", "size", "color", "stock"])


def compute_batch_analytics(
    rows: Iterable[dict[str, Any]],
    stocked_variants: Iterable[dict[str, Any]] | None = None,
    selected_batch: str = "Semua Batch",
    selected_sizes: list[str] | None = None,
    selected_colors: list[str] | None = None,
    period_mode: str = "batch",
    selected_month: str = "Semua Bulan",
) -> dict[str, Any]:
    """Hitung seluruh metrik dashboard penjualan (mode per batch maupun per bulan) menggunakan Pandas."""
    mode = "month" if str(period_mode or "").strip().lower() == "month" else "batch"

    all_df = _normalize_sales_df(rows)
    stocked_df = _normalize_stocked_df(stocked_variants)

    total_rows = int(len(all_df))

    if all_df.empty:
        return {
            "period_mode": mode,
            "selected_batch": "Semua Batch",
            "selected_month": "Semua Bulan",
            "selected_month_label": "Semua Bulan",
            "batches": [],
            "months": [],
            "available_sizes": [],
            "available_colors": [],
            "kpis": {
                "total_revenue": 0,
                "total_pcs": 0,
                "unique_customers": 0,
                "avg_price": 0,
                "prev_batch": None,
                "prev_period": None,
                "revenue_delta": None,
                "pcs_delta": None,
                "total_rows": 0,
                "filtered_rows_count": 0,
            },
            "size_distribution": [],
            "top1_size": None,
            "top2_size": None,
            "size_gap_pct": None,
            "pickup_summary": [],
            "color_distribution": [],
            "top_valid_color": None,
            "combinations": [],
            "min_combo_qty": None,
            "max_combo_qty": None,
            "has_enough_combo_variation": False,
            "lowest_combos": [],
            "heatmap": {"sizes": [], "colors": [], "max_val": 0, "matrix": {}},
            "batch_summary": [],
            "monthly_summary": [],
            "transactions": [],
            "meta": {
                "engine": ENGINE_NAME,
                "engine_version": ENGINE_VERSION,
                "calculated_by": "pandas",
            },
        }

    # Daftar batch terurut
    batches_df = (
        all_df[["batch", "batch_num"]]
        .drop_duplicates()
        .sort_values(["batch_num", "batch"], ascending=[True, True])
    )
    batches_sorted = batches_df["batch"].tolist()
    active_batches_set = set(batches_sorted)

    # Daftar bulan terurut kronologis
    months_df = (
        all_df[["month_key", "month_label"]]
        .drop_duplicates()
        .sort_values("month_key", ascending=True)
    )
    months_list = [
        {"key": row["month_key"], "label": row["month_label"]}
        for _, row in months_df.iterrows()
    ]
    month_label_map = {m["key"]: m["label"] for m in months_list}
    month_keys_sorted = [m["key"] for m in months_list]

    relevant_stocked = (
        stocked_df[stocked_df["batch"].isin(active_batches_set)]
        if not stocked_df.empty
        else stocked_df
    )

    available_sizes = sorted(
        set(all_df["size"].dropna().tolist())
        | (set(relevant_stocked["size"].dropna().tolist()) if not relevant_stocked.empty else set()),
        key=lambda s: (size_order_index(s), s),
    )
    available_colors = sorted(
        set(all_df["color"].dropna().tolist())
        | (set(relevant_stocked["color"].dropna().tolist()) if not relevant_stocked.empty else set())
    )

    effective_batch = (
        selected_batch
        if selected_batch == "Semua Batch" or selected_batch in active_batches_set
        else "Semua Batch"
    )
    effective_month = (
        selected_month
        if selected_month == "Semua Bulan" or selected_month in month_label_map
        else "Semua Bulan"
    )
    effective_month_label = (
        "Semua Bulan"
        if effective_month == "Semua Bulan"
        else month_label_map.get(effective_month, effective_month)
    )

    # None = semua terpilih; list kosong [] = tidak ada yang dipilih (hasil kosong)
    size_mask = (
        all_df["size"].isin([str(s).strip().upper() for s in selected_sizes])
        if selected_sizes is not None
        else pd.Series(True, index=all_df.index)
    )
    color_mask = (
        all_df["color"].isin([str(c).strip() for c in selected_colors])
        if selected_colors is not None
        else pd.Series(True, index=all_df.index)
    )

    size_color_df = all_df[size_mask & color_mask]

    if mode == "month":
        filtered_df = (
            size_color_df[size_color_df["month_key"] == effective_month]
            if effective_month != "Semua Bulan"
            else size_color_df
        )
    else:
        filtered_df = (
            size_color_df[size_color_df["batch"] == effective_batch]
            if effective_batch != "Semua Batch"
            else size_color_df
        )

    if not relevant_stocked.empty:
        stocked_mask = pd.Series(True, index=relevant_stocked.index)
        if selected_sizes is not None:
            stocked_mask &= relevant_stocked["size"].isin(
                [str(s).strip().upper() for s in selected_sizes]
            )
        if selected_colors is not None:
            stocked_mask &= relevant_stocked["color"].isin(
                [str(c).strip() for c in selected_colors]
            )
        if mode == "batch" and effective_batch != "Semua Batch":
            stocked_mask &= relevant_stocked["batch"] == effective_batch
        filtered_stocked = relevant_stocked[stocked_mask]
    else:
        filtered_stocked = relevant_stocked

    # ---------- KPI Utama & Delta Antar Periode (Batch / Bulan) ----------
    total_revenue = int(filtered_df["total_price"].sum())
    total_pcs = int(filtered_df["quantity"].sum())
    unique_customers = int(
        filtered_df["customer_name"]
        .astype(str)
        .str.strip()
        .str.lower()
        .replace("", pd.NA)
        .dropna()
        .nunique()
    )
    avg_price = round(total_revenue / total_pcs) if total_pcs > 0 else 0

    prev_period: str | None = None
    revenue_delta: int | None = None
    pcs_delta: int | None = None

    if mode == "month":
        if effective_month != "Semua Bulan":
            curr_idx = month_keys_sorted.index(effective_month)
            if curr_idx > 0:
                prev_key = month_keys_sorted[curr_idx - 1]
                prev_period = month_label_map.get(prev_key, prev_key)
                prev_df = size_color_df[size_color_df["month_key"] == prev_key]
                revenue_delta = total_revenue - int(prev_df["total_price"].sum())
                pcs_delta = total_pcs - int(prev_df["quantity"].sum())
    else:
        if effective_batch != "Semua Batch":
            curr_idx = batches_sorted.index(effective_batch)
            if curr_idx > 0:
                prev_period = batches_sorted[curr_idx - 1]
                prev_df = size_color_df[size_color_df["batch"] == prev_period]
                revenue_delta = total_revenue - int(prev_df["total_price"].sum())
                pcs_delta = total_pcs - int(prev_df["quantity"].sum())

    # ---------- Distribusi Ukuran & Rasio Belum Lunas/Diambil ----------
    if not filtered_df.empty:
        tmp_size = filtered_df.assign(
            unpicked_qty=filtered_df["quantity"].where(filtered_df["is_unpicked"], 0)
        )
        size_grp = (
            tmp_size.groupby("size", as_index=False)
            .agg(quantity=("quantity", "sum"), belum_diambil=("unpicked_qty", "sum"))
        )
        size_grp["size_order"] = size_grp["size"].map(size_order_index)
        size_grp = size_grp.sort_values(["size_order", "size"])

        size_distribution = [
            {
                "size": row["size"],
                "quantity": int(row["quantity"]),
                "pct": round(float(row["quantity"]) / total_pcs * 100, 1) if total_pcs > 0 else 0.0,
                "total_booking": int(row["quantity"]),
                "belum_diambil": int(row["belum_diambil"]),
                "pct_belum_diambil": (
                    round(float(row["belum_diambil"]) / float(row["quantity"]) * 100, 1)
                    if row["quantity"] > 0
                    else 0.0
                ),
            }
            for _, row in size_grp.iterrows()
        ]
    else:
        size_distribution = []

    size_ranked = sorted(
        size_distribution,
        key=lambda d: (-d["quantity"], size_order_index(d["size"]), d["size"]),
    )
    top1_size = size_ranked[0] if len(size_ranked) >= 1 else None
    top2_size = size_ranked[1] if len(size_ranked) >= 2 else None
    size_gap_pct = (
        round(top1_size["pct"] - top2_size["pct"], 1) if top1_size and top2_size else None
    )

    pickup_summary = sorted(
        size_distribution,
        key=lambda d: (-d["pct_belum_diambil"], -d["belum_diambil"], size_order_index(d["size"])),
    )

    # ---------- Preferensi Warna ----------
    if not filtered_df.empty:
        color_grp = (
            filtered_df.groupby("color", as_index=False)["quantity"]
            .sum()
            .sort_values(["quantity", "color"], ascending=[False, True])
        )
        color_distribution = [
            {
                "color": row["color"],
                "quantity": int(row["quantity"]),
                "pct": round(float(row["quantity"]) / total_pcs * 100, 1) if total_pcs > 0 else 0.0,
            }
            for _, row in color_grp.iterrows()
        ]
    else:
        color_distribution = []

    valid_colors = [c for c in color_distribution if c["color"].strip().lower() != "unknown"]
    top_valid_color = valid_colors[0] if valid_colors else None

    # ---------- Kombinasi Ukuran-Warna & Heatmap ----------
    combo_totals: dict[tuple[str, str], dict[str, int]] = {}
    if not filtered_stocked.empty:
        for _, row in filtered_stocked[["size", "color"]].drop_duplicates().iterrows():
            combo_totals[(row["size"], row["color"])] = {"quantity": 0, "revenue": 0}

    valid_color_sales = (
        filtered_df[filtered_df["color"].str.lower() != "unknown"]
        if not filtered_df.empty
        else filtered_df
    )
    if not valid_color_sales.empty:
        combo_grp = valid_color_sales.groupby(["size", "color"], as_index=False).agg(
            quantity=("quantity", "sum"),
            revenue=("total_price", "sum"),
        )
        for _, row in combo_grp.iterrows():
            key = (row["size"], row["color"])
            entry = combo_totals.setdefault(key, {"quantity": 0, "revenue": 0})
            entry["quantity"] += int(row["quantity"])
            entry["revenue"] += int(row["revenue"])

    combinations = sorted(
        [
            {
                "size": size,
                "color": color,
                "quantity": vals["quantity"],
                "revenue": vals["revenue"],
                "pct": round(vals["quantity"] / total_pcs * 100, 1) if total_pcs > 0 else 0.0,
            }
            for (size, color), vals in combo_totals.items()
        ],
        key=lambda c: (c["quantity"], size_order_index(c["size"]), c["color"]),
    )

    min_combo_qty = combinations[0]["quantity"] if combinations else None
    max_combo_qty = combinations[-1]["quantity"] if combinations else None
    has_enough_combo_variation = (
        len(combinations) >= 2
        and min_combo_qty is not None
        and max_combo_qty is not None
        and min_combo_qty < max_combo_qty
    )
    lowest_combos = (
        [c for c in combinations if c["quantity"] == min_combo_qty][:5]
        if has_enough_combo_variation
        else []
    )

    heat_sizes = sorted(
        set(filtered_df["size"].dropna().tolist())
        | (set(filtered_stocked["size"].dropna().tolist()) if not filtered_stocked.empty else set()),
        key=lambda s: (size_order_index(s), s),
    )
    heat_colors = sorted(
        set(filtered_df["color"].dropna().tolist())
        | (set(filtered_stocked["color"].dropna().tolist()) if not filtered_stocked.empty else set())
    )

    matrix: dict[str, dict[str, int]] = {
        s: {c: 0 for c in heat_colors} for s in heat_sizes
    }
    heat_max = 0
    if not filtered_df.empty:
        pivot = filtered_df.pivot_table(
            index="size",
            columns="color",
            values="quantity",
            aggfunc="sum",
            fill_value=0,
        )
        for s in pivot.index:
            for c in pivot.columns:
                val = int(pivot.loc[s, c])
                if s in matrix and c in matrix[s]:
                    matrix[s][c] = val
                    if val > heat_max:
                        heat_max = val

    # ---------- Ringkasan Tren Antar Batch ----------
    batch_summary: list[dict[str, Any]] = []
    if not size_color_df.empty:
        per_batch = (
            size_color_df.assign(
                customer_key=size_color_df["customer_name"].astype(str).str.strip().str.lower()
            )
            .groupby(["batch", "batch_num"], as_index=False)
            .agg(
                total_pcs=("quantity", "sum"),
                total_revenue=("total_price", "sum"),
                unique_buyers=("customer_key", lambda s: s.replace("", pd.NA).dropna().nunique()),
            )
            .sort_values(["batch_num", "batch"], ascending=[True, True])
        )

        batch_size_grp = (
            size_color_df.groupby(["batch", "size"], as_index=False)["quantity"].sum()
        )
        batch_size_grp["size_order"] = batch_size_grp["size"].map(size_order_index)
        batch_size_top = (
            batch_size_grp.sort_values(
                ["batch", "quantity", "size_order"], ascending=[True, False, True]
            )
            .drop_duplicates("batch")
            .set_index("batch")["size"]
            .to_dict()
        )

        for _, row in per_batch.iterrows():
            b_name = row["batch"]
            batch_summary.append(
                {
                    "batch": b_name,
                    "label": b_name,
                    "total_pcs": int(row["total_pcs"]),
                    "total_revenue": int(row["total_revenue"]),
                    "unique_buyers": int(row["unique_buyers"]),
                    "top_size": batch_size_top.get(b_name, "-"),
                }
            )

    # ---------- Ringkasan Tren Per Bulan ----------
    monthly_summary: list[dict[str, Any]] = []
    if not size_color_df.empty:
        per_month = (
            size_color_df.assign(
                customer_key=size_color_df["customer_name"].astype(str).str.strip().str.lower()
            )
            .groupby(["month_key", "month_label"], as_index=False)
            .agg(
                total_pcs=("quantity", "sum"),
                total_revenue=("total_price", "sum"),
                unique_buyers=("customer_key", lambda s: s.replace("", pd.NA).dropna().nunique()),
            )
            .sort_values("month_key", ascending=True)
        )

        month_size_grp = (
            size_color_df.groupby(["month_key", "size"], as_index=False)["quantity"].sum()
        )
        month_size_grp["size_order"] = month_size_grp["size"].map(size_order_index)
        month_size_top = (
            month_size_grp.sort_values(
                ["month_key", "quantity", "size_order"], ascending=[True, False, True]
            )
            .drop_duplicates("month_key")
            .set_index("month_key")["size"]
            .to_dict()
        )

        for _, row in per_month.iterrows():
            m_key = row["month_key"]
            m_label = row["month_label"]
            monthly_summary.append(
                {
                    "month_key": m_key,
                    "month_label": m_label,
                    "label": m_label,
                    "total_pcs": int(row["total_pcs"]),
                    "total_revenue": int(row["total_revenue"]),
                    "unique_buyers": int(row["unique_buyers"]),
                    "top_size": month_size_top.get(m_key, "-"),
                }
            )

    transactions = [
        {
            "order_id": row["order_id"],
            "order_code": row["order_code"],
            "created_at": row["created_at"],
            "date": row["date"],
            "month_key": row["month_key"],
            "month_label": row["month_label"],
            "customer_name": row["customer_name"],
            "source": row["source"],
            "order_status": row["order_status"],
            "pickup_status": row["pickup_status"],
            "is_unpicked": bool(row["is_unpicked"]),
            "product_name": row["product_name"],
            "batch": row["batch"],
            "size": row["size"],
            "color": row["color"],
            "quantity": int(row["quantity"]),
            "unit_price": int(row["unit_price"]),
            "total_price": int(row["total_price"]),
        }
        for _, row in filtered_df.iterrows()
    ]

    return {
        "period_mode": mode,
        "selected_batch": effective_batch,
        "selected_month": effective_month,
        "selected_month_label": effective_month_label,
        "batches": batches_sorted,
        "months": months_list,
        "available_sizes": available_sizes,
        "available_colors": available_colors,
        "kpis": {
            "total_revenue": total_revenue,
            "total_pcs": total_pcs,
            "unique_customers": unique_customers,
            "avg_price": avg_price,
            "prev_batch": prev_period,
            "prev_period": prev_period,
            "revenue_delta": revenue_delta,
            "pcs_delta": pcs_delta,
            "total_rows": total_rows,
            "filtered_rows_count": len(transactions),
        },
        "size_distribution": size_distribution,
        "top1_size": top1_size,
        "top2_size": top2_size,
        "size_gap_pct": size_gap_pct,
        "pickup_summary": pickup_summary,
        "color_distribution": color_distribution,
        "top_valid_color": top_valid_color,
        "combinations": combinations,
        "min_combo_qty": min_combo_qty,
        "max_combo_qty": max_combo_qty,
        "has_enough_combo_variation": has_enough_combo_variation,
        "lowest_combos": lowest_combos,
        "heatmap": {
            "sizes": heat_sizes,
            "colors": heat_colors,
            "max_val": heat_max,
            "matrix": matrix,
        },
        "batch_summary": batch_summary,
        "monthly_summary": monthly_summary,
        "transactions": transactions,
        "meta": {
            "engine": ENGINE_NAME,
            "engine_version": ENGINE_VERSION,
            "calculated_by": "pandas",
        },
    }


def compute_best_sellers(
    rows: Iterable[dict[str, Any]],
    products: Iterable[dict[str, Any]],
    limit: int = 3,
    target_month: str | None = None,
) -> dict[str, Any]:
    """Hitung peringkat produk terlaris (prioritas bulan berjalan, lalu keseluruhan, lalu katalog aktif)."""
    now_local = datetime.now(BUSINESS_TZ)
    current_month_key = target_month or f"{now_local.year:04d}-{now_local.month:02d}"
    try:
        yr_str, mo_str = current_month_key.split("-")
        month_label = f"{MONTH_NAMES_ID[int(mo_str)]} {int(yr_str)}"
    except Exception:
        month_label = f"{MONTH_NAMES_ID[now_local.month]} {now_local.year}"

    active_products: list[dict[str, Any]] = []
    active_by_id: dict[int, dict[str, Any]] = {}
    for p in products or []:
        try:
            pid = int(p.get("id"))
        except (TypeError, ValueError):
            continue
        stock_total = int(pd.to_numeric(p.get("stock_total", 0), errors="coerce") or 0)
        item = {
            "product_id": pid,
            "product_name": str(p.get("name") or f"Produk #{pid}").strip(),
            "stock_total": stock_total,
        }
        active_products.append(item)
        active_by_id[pid] = item

    # Normalisasi baris penjualan yang memiliki product_id valid dan bukan CANCELLED
    sale_records: list[dict[str, Any]] = []
    for raw in rows or []:
        if _is_cancelled(raw.get("order_status"), raw.get("status")):
            continue
        try:
            pid = int(raw.get("product_id"))
        except (TypeError, ValueError):
            continue
        if pid not in active_by_id:
            continue

        qty = int(pd.to_numeric(raw.get("quantity", raw.get("qty", 0)), errors="coerce") or 0)
        if qty <= 0:
            continue
        unit_price = float(pd.to_numeric(raw.get("unit_price", 0), errors="coerce") or 0)
        total_raw = raw.get("total_price")
        total_val = pd.to_numeric(total_raw, errors="coerce") if total_raw is not None else float("nan")
        total_price = float(total_val) if pd.notna(total_val) else qty * unit_price
        month_key, _ = _parse_month(raw.get("created_at"), raw.get("date"))

        sale_records.append(
            {
                "product_id": pid,
                "month_key": month_key,
                "quantity": qty,
                "total_price": round(total_price),
            }
        )

    month_stats: dict[int, tuple[int, int]] = {}
    all_stats: dict[int, tuple[int, int]] = {}

    if sale_records:
        df = pd.DataFrame(sale_records)
        all_grp = df.groupby("product_id", as_index=False).agg(
            qty=("quantity", "sum"), rev=("total_price", "sum")
        )
        for _, r in all_grp.iterrows():
            all_stats[int(r["product_id"])] = (int(r["qty"]), int(r["rev"]))

        curr_df = df[df["month_key"] == current_month_key]
        if not curr_df.empty:
            curr_grp = curr_df.groupby("product_id", as_index=False).agg(
                qty=("quantity", "sum"), rev=("total_price", "sum")
            )
            for _, r in curr_grp.iterrows():
                month_stats[int(r["product_id"])] = (int(r["qty"]), int(r["rev"]))

    ranked: list[dict[str, Any]] = []
    for prod in active_products:
        pid = prod["product_id"]
        cm_qty, cm_rev = month_stats.get(pid, (0, 0))
        all_qty, all_rev = all_stats.get(pid, (0, 0))
        ranked.append(
            {
                "product_id": pid,
                "product_name": prod["product_name"],
                "current_month_qty": cm_qty,
                "current_month_revenue": cm_rev,
                "total_qty": all_qty,
                "total_revenue": all_rev,
                "stock_total": prod["stock_total"],
            }
        )

    # Prioritas urutan:
    # 1) Terjual paling banyak pada bulan ini (qty lalu revenue)
    # 2) Terjual paling banyak secara keseluruhan (qty lalu revenue)
    # 3) Masih punya stok > 0 terlebih dahulu
    ranked.sort(
        key=lambda x: (
            -x["current_month_qty"],
            -x["current_month_revenue"],
            -x["total_qty"],
            -x["total_revenue"],
            -(1 if x["stock_total"] > 0 else 0),
            x["product_id"],
        )
    )

    if any(x["current_month_qty"] > 0 for x in ranked):
        source_scope = "current_month"
    elif any(x["total_qty"] > 0 for x in ranked):
        source_scope = "all_time"
    else:
        source_scope = "catalog_fallback"

    safe_limit = max(1, min(int(limit or 3), 12))
    return {
        "month_key": current_month_key,
        "month_label": month_label,
        "source_scope": source_scope,
        "top_product_ids": [x["product_id"] for x in ranked[:safe_limit]],
        "ranked_products": ranked,
        "meta": {
            "engine": ENGINE_NAME,
            "engine_version": ENGINE_VERSION,
            "calculated_by": "pandas",
        },
    }
