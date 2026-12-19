"""Unit test untuk modul perhitungan analitik dashboard Data Science (Pandas)."""

import unittest

from api.analytics import compute_batch_analytics, compute_best_sellers


SAMPLE_ROWS = [
    {
        "order_id": "TNS-001",
        "order_code": "TNS-001",
        "created_at": "2026-10-12T04:00:00Z",
        "customer_name": "Andi",
        "order_status": "CONFIRMED",
        "product_name": "TNS Fortis Waffle",
        "batch": "Batch 1",
        "size": "L",
        "color": "Unknown",  # harus ter-infer menjadi Hitam dari nama produk Fortis
        "quantity": 2,
        "unit_price": 150000,
        "total_price": 300000,
    },
    {
        "order_id": "TNS-002",
        "order_code": "TNS-002",
        "created_at": "2026-10-20T05:00:00Z",
        "customer_name": "Budi",
        "order_status": "PENDING",
        "product_name": "TNS Essence #White",
        "batch": "Batch 1",
        "size": "M",
        "color": "Putih",
        "quantity": 1,
        "unit_price": 135000,
        "total_price": 135000,
    },
    {
        "order_id": "TNS-003",
        "order_code": "TNS-003",
        "created_at": "2026-11-05T06:00:00Z",
        "customer_name": "Citra",
        "order_status": "COMPLETED",
        "product_name": "TNS Workshirt",
        "batch": "Batch 2",
        "size": "L",
        "color": "Hitam",
        "quantity": 3,
        "unit_price": 160000,
        "total_price": 480000,
    },
    {
        "order_id": "TNS-004",
        "order_code": "TNS-004",
        "created_at": "2026-11-18T07:00:00Z",
        "customer_name": "andi",  # sama dengan Andi (case-insensitive)
        "order_status": "WAITING_PAYMENT",
        "product_name": "TNS Workshirt",
        "batch": "Batch 2",
        "size": "M",
        "color": "Navy",
        "quantity": 1,
        "unit_price": 160000,
        "total_price": 160000,
    },
    {
        "order_id": "TNS-005",
        "order_code": "TNS-005",
        "created_at": "2026-11-25T07:00:00Z",
        "customer_name": "Dodi",
        "order_status": "CANCELLED",  # harus diabaikan
        "product_name": "TNS Workshirt",
        "batch": "Batch 2",
        "size": "XL",
        "color": "Hitam",
        "quantity": 5,
        "unit_price": 160000,
        "total_price": 800000,
    },
]

STOCKED_VARIANTS = [
    {"batch": "Batch 2", "size": "XL", "color": "Navy", "stock": 4},
    {"batch": "Batch 2", "size": "L", "color": "Hitam", "stock": 2},
]


class TestBatchAnalytics(unittest.TestCase):
    def test_empty_rows(self):
        res = compute_batch_analytics([])
        self.assertEqual(res["selected_batch"], "Semua Batch")
        self.assertEqual(res["kpis"]["total_revenue"], 0)
        self.assertEqual(res["kpis"]["total_pcs"], 0)
        self.assertEqual(res["kpis"]["total_rows"], 0)
        self.assertEqual(res["meta"]["calculated_by"], "pandas")

    def test_all_batches_metrics_and_bq(self):
        res = compute_batch_analytics(SAMPLE_ROWS, STOCKED_VARIANTS)

        # Cancelled row excluded -> 4 rows, 7 pcs, Rp 1.075.000, 3 unique customers
        self.assertEqual(res["batches"], ["Batch 1", "Batch 2"])
        self.assertEqual(res["kpis"]["total_rows"], 4)
        self.assertEqual(res["kpis"]["total_pcs"], 7)
        self.assertEqual(res["kpis"]["total_revenue"], 1_075_000)
        self.assertEqual(res["kpis"]["unique_customers"], 3)
        self.assertIsNone(res["kpis"]["prev_batch"])

        # BQ 1.1: L (5 pcs / 71.4%) vs M (2 pcs / 28.6%) -> gap 42.8
        self.assertEqual(res["top1_size"]["size"], "L")
        self.assertEqual(res["top1_size"]["quantity"], 5)
        self.assertEqual(res["top2_size"]["size"], "M")
        self.assertEqual(res["size_gap_pct"], 42.8)

        # BQ 1.2: M has 2 unpicked out of 2 (100%), L has 0 out of 5 (0%)
        self.assertEqual(res["pickup_summary"][0]["size"], "M")
        self.assertEqual(res["pickup_summary"][0]["pct_belum_diambil"], 100.0)

        # BQ 2.1: Hitam inferred from Fortis + Batch 2 Hitam = 5 pcs
        self.assertEqual(res["top_valid_color"]["color"], "Hitam")
        self.assertEqual(res["top_valid_color"]["quantity"], 5)

        # BQ 2.2: XL - Navy (stocked with 0 sales) appears as lowest combo
        self.assertTrue(res["has_enough_combo_variation"])
        self.assertEqual(res["min_combo_qty"], 0)
        self.assertEqual(res["lowest_combos"][0]["size"], "XL")
        self.assertEqual(res["lowest_combos"][0]["color"], "Navy")
        self.assertEqual(res["lowest_combos"][0]["revenue"], 0)

        # Heatmap matrix
        self.assertEqual(res["heatmap"]["matrix"]["L"]["Hitam"], 5)
        self.assertEqual(res["heatmap"]["matrix"]["XL"]["Navy"], 0)
        self.assertEqual(res["heatmap"]["max_val"], 5)

        # Batch summary includes top_size
        self.assertEqual(len(res["batch_summary"]), 2)
        self.assertEqual(res["batch_summary"][0]["batch"], "Batch 1")
        self.assertEqual(res["batch_summary"][0]["top_size"], "L")
        self.assertEqual(res["batch_summary"][1]["batch"], "Batch 2")
        self.assertEqual(res["batch_summary"][1]["top_size"], "L")

    def test_single_batch_delta_vs_previous(self):
        res = compute_batch_analytics(
            SAMPLE_ROWS, STOCKED_VARIANTS, selected_batch="Batch 2"
        )
        self.assertEqual(res["selected_batch"], "Batch 2")
        self.assertEqual(res["kpis"]["prev_batch"], "Batch 1")
        # Batch 2: 640.000 (4 pcs) vs Batch 1: 435.000 (3 pcs)
        self.assertEqual(res["kpis"]["revenue_delta"], 205_000)
        self.assertEqual(res["kpis"]["pcs_delta"], 1)

    def test_empty_filter_list_returns_zero_rows(self):
        res = compute_batch_analytics(
            SAMPLE_ROWS, STOCKED_VARIANTS, selected_sizes=[]
        )
        self.assertEqual(res["kpis"]["total_rows"], 4)
        self.assertEqual(res["kpis"]["filtered_rows_count"], 0)
        self.assertEqual(res["kpis"]["total_pcs"], 0)
        self.assertEqual(res["transactions"], [])

    def test_monthly_mode_and_delta(self):
        res = compute_batch_analytics(
            SAMPLE_ROWS,
            STOCKED_VARIANTS,
            period_mode="month",
            selected_month="2026-11",
        )
        self.assertEqual(res["period_mode"], "month")
        self.assertEqual(res["selected_month"], "2026-11")
        self.assertEqual(res["selected_month_label"], "Nov 2026")
        self.assertEqual([m["key"] for m in res["months"]], ["2026-10", "2026-11"])
        self.assertEqual(len(res["monthly_summary"]), 2)
        self.assertEqual(res["monthly_summary"][0]["month_label"], "Okt 2026")
        self.assertEqual(res["monthly_summary"][1]["month_label"], "Nov 2026")
        # Nov 2026: 640.000 (4 pcs) vs Okt 2026: 435.000 (3 pcs)
        self.assertEqual(res["kpis"]["prev_period"], "Okt 2026")
        self.assertEqual(res["kpis"]["revenue_delta"], 205_000)
        self.assertEqual(res["kpis"]["pcs_delta"], 1)

    def test_best_sellers_ranking_prioritizes_current_month(self):
        products = [
            {"id": 1, "name": "Produk A", "stock_total": 5},
            {"id": 2, "name": "Produk B", "stock_total": 3},
            {"id": 3, "name": "Produk C", "stock_total": 0},
            {"id": 4, "name": "Produk D", "stock_total": 10},
        ]
        rows = [
            # Bulan lalu: Produk C paling banyak
            {"product_id": 3, "order_status": "CONFIRMED", "created_at": "2026-11-10T05:00:00Z", "quantity": 10, "unit_price": 200000},
            # Bulan ini (2026-12): Produk B paling laris, lalu Produk A
            {"product_id": 2, "order_status": "CONFIRMED", "created_at": "2026-12-05T05:00:00Z", "quantity": 6, "unit_price": 200000},
            {"product_id": 1, "order_status": "COMPLETED", "created_at": "2026-12-08T05:00:00Z", "quantity": 3, "unit_price": 200000},
            # Dibatalkan harus diabaikan
            {"product_id": 4, "order_status": "CANCELLED", "created_at": "2026-12-09T05:00:00Z", "quantity": 50, "unit_price": 200000},
        ]
        res = compute_best_sellers(rows, products, limit=3, target_month="2026-12")
        self.assertEqual(res["source_scope"], "current_month")
        self.assertEqual(res["month_label"], "Des 2026")
        # Urutan: 2 (6 pcs Des), 1 (3 pcs Des), 3 (10 pcs all-time)
        self.assertEqual(res["top_product_ids"], [2, 1, 3])


if __name__ == "__main__":
    unittest.main()
