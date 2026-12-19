"""Layanan FastAPI Data Science untuk Dashboard Penjualan per Batch Trust & Sons.

Menyediakan endpoint analitik berbasis Pandas yang dipanggil secara server-to-server
oleh backend Express (`trustnsons-backend`) menggunakan token `X-API-Key` atau
`Authorization: Bearer <token>`.
"""

from __future__ import annotations

import os
import secrets
from typing import Any, Literal

import pandas as pd
from dotenv import load_dotenv
from fastapi import Depends, FastAPI, HTTPException, Request
from fastapi.encoders import jsonable_encoder
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from fastapi.security import APIKeyHeader, HTTPAuthorizationCredentials, HTTPBearer
from pydantic import BaseModel, ConfigDict, Field

from .analytics import (
    ENGINE_NAME,
    ENGINE_VERSION,
    compute_batch_analytics,
    compute_best_sellers,
)

load_dotenv()

MAX_ROWS = 50_000
MAX_STOCKED_VARIANTS = 10_000

app = FastAPI(
    title="Trust & Sons - Data Science Dashboard API",
    description=(
        "API analitik Data Science (Pandas) untuk fitur Dashboard Penjualan per Batch "
        "pada panel admin Trust & Sons. Dipanggil oleh backend Express dengan header "
        "`X-API-Key: <DS_API_KEY>` atau `Authorization: Bearer <DS_API_KEY>`."
    ),
    version=ENGINE_VERSION,
)


@app.exception_handler(RequestValidationError)
async def _validation_error(_: Request, exc: RequestValidationError):
    pesan = []
    for err in exc.errors():
        loc = ".".join(str(x) for x in err.get("loc", []) if x not in ("body", "query", "path"))
        msg = err.get("msg", "tidak valid")
        pesan.append(f"{loc}: {msg}" if loc else msg)
    return JSONResponse(
        status_code=422,
        content={
            "detail": "; ".join(pesan) or "Payload analitik tidak valid.",
            "errors": jsonable_encoder(exc.errors()),
        },
    )


bearer_scheme = HTTPBearer(auto_error=False)
api_key_scheme = APIKeyHeader(name="X-API-Key", auto_error=False)


def _expected_api_key() -> str:
    return (os.getenv("DS_API_KEY") or os.getenv("ADMIN_SERVICE_TOKEN") or "").strip()


def require_service_token(
    creds: HTTPAuthorizationCredentials | None = Depends(bearer_scheme),
    api_key: str | None = Depends(api_key_scheme),
) -> None:
    expected = _expected_api_key()
    if not expected:
        raise HTTPException(
            503,
            "DS_API_KEY belum diatur di server Data Science.",
        )
    token = (creds.credentials if creds else "") or (api_key or "")
    if not token or not secrets.compare_digest(token.encode(), expected.encode()):
        raise HTTPException(
            401,
            "Tidak berwenang: token layanan Data Science salah atau tidak dikirim.",
        )


# ---------- Skema Request & Response ----------
class SalesRowInput(BaseModel):
    model_config = ConfigDict(extra="ignore")

    order_id: str | int | None = None
    order_code: str | None = None
    created_at: str | None = None
    date: str | None = None
    customer_name: str | None = "Pelanggan"
    source: str | None = "Website"
    order_status: str | None = None
    status: str | None = None
    payment_status: str | None = None
    product_name: str | None = "Produk T&S"
    batch: str | None = "Batch 1"
    batch_name: str | None = None
    size: str = Field(..., min_length=1, max_length=20)
    color: str | None = "Unknown"
    quantity: int = Field(..., ge=0, le=100_000)
    unit_price: float = Field(..., ge=0, le=1_000_000_000)
    total_price: float | None = Field(None, ge=0)


class StockedVariantInput(BaseModel):
    model_config = ConfigDict(extra="ignore")

    batch: str | None = "Batch 1"
    batch_name: str | None = None
    product_name: str | None = ""
    size: str = Field(..., min_length=1, max_length=20)
    color: str | None = "Unknown"
    stock: int = Field(..., ge=0, le=1_000_000)


class BatchAnalyticsRequest(BaseModel):
    model_config = ConfigDict(
        json_schema_extra={
            "examples": [
                {
                    "batch": "Semua Batch",
                    "sizes": None,
                    "colors": None,
                    "rows": [
                        {
                            "order_id": "TNS-001",
                            "order_code": "TNS-001",
                            "customer_name": "CUST-001",
                            "order_status": "CONFIRMED",
                            "product_name": "TNS Fortis Waffle",
                            "batch": "Batch 1",
                            "size": "L",
                            "color": "Hitam",
                            "quantity": 2,
                            "unit_price": 150000,
                            "total_price": 300000,
                        },
                        {
                            "order_id": "TNS-002",
                            "order_code": "TNS-002",
                            "customer_name": "CUST-002",
                            "order_status": "PENDING",
                            "product_name": "TNS Essence White",
                            "batch": "Batch 2",
                            "size": "M",
                            "color": "Putih",
                            "quantity": 1,
                            "unit_price": 135000,
                            "total_price": 135000,
                        },
                    ],
                    "stocked_variants": [
                        {"batch": "Batch 2", "size": "XL", "color": "Navy", "stock": 5}
                    ],
                }
            ]
        }
    )

    rows: list[SalesRowInput] = Field(default_factory=list, max_length=MAX_ROWS)
    stocked_variants: list[StockedVariantInput] = Field(
        default_factory=list, max_length=MAX_STOCKED_VARIANTS
    )
    period_mode: Literal["batch", "month"] = Field("batch")
    batch: str = Field("Semua Batch", max_length=80)
    month: str = Field("Semua Bulan", max_length=40)
    sizes: list[str] | None = None
    colors: list[str] | None = None


@app.get("/health")
def health() -> dict[str, Any]:
    """Cek status layanan Data Science tanpa token."""
    return {
        "status": "ok",
        "service": ENGINE_NAME,
        "version": ENGINE_VERSION,
        "pandas_version": pd.__version__,
    }


@app.post("/v1/dashboard/batch-analytics", dependencies=[Depends(require_service_token)])
def batch_analytics(req: BatchAnalyticsRequest) -> dict[str, Any]:
    """Hitung KPI, distribusi ukuran (BQ 1.1), rasio belum diambil (BQ 1.2),
    preferensi warna (BQ 2.1), kombinasi & heatmap (BQ 2.2), serta tren antar batch."""
    return compute_batch_analytics(
        rows=[r.model_dump() for r in req.rows],
        stocked_variants=[v.model_dump() for v in req.stocked_variants],
        selected_batch=req.batch or "Semua Batch",
        selected_sizes=req.sizes,
        selected_colors=req.colors,
        period_mode=req.period_mode,
        selected_month=req.month or "Semua Bulan",
    )


class BestSellerSaleRow(BaseModel):
    model_config = ConfigDict(extra="ignore")

    product_id: int
    order_status: str | None = None
    status: str | None = None
    created_at: str | None = None
    date: str | None = None
    quantity: int = Field(..., ge=0, le=100_000)
    unit_price: float = Field(0, ge=0)
    total_price: float | None = Field(None, ge=0)


class BestSellerProductInput(BaseModel):
    model_config = ConfigDict(extra="ignore")

    id: int
    name: str = ""
    stock_total: int = Field(0, ge=0)


class BestSellersRequest(BaseModel):
    rows: list[BestSellerSaleRow] = Field(default_factory=list, max_length=MAX_ROWS)
    products: list[BestSellerProductInput] = Field(default_factory=list, max_length=5000)
    limit: int = Field(3, ge=1, le=12)
    target_month: str | None = None


@app.post("/v1/dashboard/best-sellers", dependencies=[Depends(require_service_token)])
def best_sellers(req: BestSellersRequest) -> dict[str, Any]:
    """Hitung peringkat produk terlaris bulan ini (dengan fallback keseluruhan & katalog aktif)."""
    return compute_best_sellers(
        rows=[r.model_dump() for r in req.rows],
        products=[p.model_dump() for p in req.products],
        limit=req.limit,
        target_month=req.target_month,
    )
