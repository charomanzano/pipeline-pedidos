"""Genera pedidos de ejemplo, los valida y los sube al data lake (MinIO)."""
import logging
import os
from datetime import date

import boto3
import numpy as np
import pandas as pd
from dotenv import load_dotenv

logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")
log = logging.getLogger(__name__)

REGIONES = ["AMBA", "Centro", "Cuyo", "NOA", "NEA", "Patagonia"]


def generate(n=10_000, seed=42):
    """DataFrame con n pedidos falsos. Misma seed, mismos pedidos."""
    rng = np.random.default_rng(seed)

    minutos_en_noviembre = 30 * 24 * 60
    inicio = pd.Timestamp("2026-11-01")

    df = pd.DataFrame({
        "order_id": range(1, n + 1),
        "customer_id": rng.integers(1, 2001, size=n),
        "region": rng.choice(REGIONES, size=n),
        "amount": rng.uniform(500, 50_000, size=n).round(2),
        "created_at": inicio + pd.to_timedelta(
            rng.integers(0, minutos_en_noviembre, size=n), unit="m"
        ),
    })
    log.info("Generados %s pedidos", len(df))
    return df


def validate(df):
    """Error si hay order_id duplicados o amount negativo o nulo."""
    duplicados = df["order_id"].duplicated().sum()
    if duplicados > 0:
        raise ValueError(f"Hay {duplicados} order_id duplicados")

    malos = (df["amount"].isna() | (df["amount"] <= 0)).sum()
    if malos > 0:
        raise ValueError(f"Hay {malos} pedidos con amount nulo, cero o negativo")

    log.info("Validación OK")


def write(df, folder="data"):
    """Guarda CSV y Parquet, muestra cuánto pesa cada uno, devuelve la ruta del Parquet."""
    os.makedirs(folder, exist_ok=True)
    csv_path = os.path.join(folder, "orders.csv")
    parquet_path = os.path.join(folder, "orders.parquet")

    df.to_csv(csv_path, index=False)
    df.to_parquet(parquet_path, index=False)

    kb_csv = os.path.getsize(csv_path) / 1024
    kb_parquet = os.path.getsize(parquet_path) / 1024
    log.info("CSV: %.0f KB | Parquet: %.0f KB (%.1fx más chico)",
             kb_csv, kb_parquet, kb_csv / kb_parquet)
    return parquet_path


def upload(path):
    """Sube el Parquet a data-lake/raw/orders/date=AAAA-MM-DD/orders.parquet."""
    s3 = boto3.client(
        "s3",
        endpoint_url=os.getenv("MINIO_ENDPOINT", "http://localhost:9000"),
        aws_access_key_id=os.environ["MINIO_ROOT_USER"],
        aws_secret_access_key=os.environ["MINIO_ROOT_PASSWORD"],
    )
    bucket = os.getenv("MINIO_BUCKET", "data-lake")
    key = f"raw/orders/date={date.today().isoformat()}/orders.parquet"

    # Mismo nombre cada vez que corre el mismo día: si ya existe, lo pisa (idempotente)
    s3.upload_file(path, bucket, key)
    log.info("Subido a s3://%s/%s", bucket, key)


if __name__ == "__main__":
    load_dotenv()  # lee usuario y contraseña de MinIO del .env
    df = generate()
    validate(df)
    path = write(df)
    upload(path)