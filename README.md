# pipeline-pedidos

Pipeline de datos end-to-end para los pedidos de una tienda online. Genera pedidos de ejemplo, los guarda crudos en un data lake (MinIO), los transforma y los deja listos para análisis y dashboards. Es el proyecto práctico del curso de Data Engineering de Coderhouse.

## Arquitectura

```
generador / Kafka  ──►  MinIO (raw, Parquet)  ──►  PySpark / dbt  ──►  Postgres  ──►  dashboard
                                   ▲                                          
                             Airflow orquesta todo · CI en GitHub Actions
```

- **Ingesta:** los pedidos llegan en batch (generador) o en streaming (Kafka) y se guardan tal cual en `raw/` del lake, particionados por fecha.
- **Transformación:** enfoque ELT. Lo crudo queda guardado, así que se puede reprocesar si cambia una regla.
- **Servicio:** las tablas limpias van a Postgres, donde las consulta el dashboard.
- **Orquestación y calidad:** Airflow programa los jobs y los tests corren en CI antes de cada merge.

## Estructura

| Carpeta | Qué va |
|---|---|
| `infrastructure/` | docker-compose (y más adelante Kubernetes) |
| `dags/` | DAGs de Airflow |
| `dbt/` | modelos SQL |
| `jobs/` | scripts batch y streaming |
| `tests/` | tests con pytest |
| `.github/workflows/` | CI |

## Cómo levantarlo

```bash
git clone https://github.com/charomanzano/pipeline-pedidos.git
cd pipeline-pedidos
cp .env.example .env          # completá las credenciales
python -m venv .venv
source .venv/bin/activate     # en Windows: .venv\Scripts\activate
pip install -r requirements.txt
docker compose -f infrastructure/docker-compose.yml up -d   # (ejercicio 3)
```

## Flujo de trabajo

`main` es lo estable. Cada cambio va en una rama `feature/...` y entra por pull request.
