"""Deploy layanan Data Science Dashboard API (FastAPI + Pandas) ke Modal.

Pemakaian (dari folder trustnsons-data-science):
    pip install modal
    modal setup
    modal deploy modal_app.py

Buat Secret "trustnsons-ds" di dashboard Modal (Secrets -> Create -> Custom),
berisi:
    DS_API_KEY=<token_rahasia_yang_sama_dengan_backend_Express>

URL hasil deploy: https://<workspace>--trustnsons-ds.modal.run
"""

from pathlib import Path

import modal

ROOT = Path(__file__).resolve().parent

image = (
    modal.Image.debian_slim(python_version="3.12")
    .pip_install(
        "fastapi>=0.121",
        "uvicorn[standard]>=0.38",
        "pydantic>=2.12",
        "python-dotenv>=1.1",
        "pandas>=2.2",
        "numpy>=2.0",
    )
    .env({"PYTHONUNBUFFERED": "1"})
    .add_local_python_source("api")
)

app = modal.App("trustnsons-ds", image=image)


@app.function(
    secrets=[modal.Secret.from_name("trustnsons-ds")],
    cpu=0.5,
    memory=512,
    timeout=120,
    scaledown_window=120,
    max_containers=2,
)
@modal.concurrent(max_inputs=50)
@modal.asgi_app(label="trustnsons-ds")
def fastapi_app():
    from api.main import app as web_app

    return web_app
