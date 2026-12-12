"""Define the scheduled Airflow workflow for the daily FX pipeline."""

from datetime import datetime, timedelta
from airflow import DAG  # type: ignore[import-not-found]
from airflow.operators.python import PythonOperator  # type: ignore[import-not-found]
from scripts.ingest import run as ingest
from scripts.clean import clean_rates
from scripts.load import run as load
from scripts.summary import run as summarize

DEFAULT_ARGS={"owner":"nicholas","depends_on_past":False,"retries":2,"retry_delay":timedelta(minutes=5)}
# Chain ingestion, cleaning, loading, and summary so each stage waits for its input.
with DAG(
    dag_id="nairawatch_fx_pipeline",
    description="Daily NGN FX pipeline for USD, GBP, EUR and CNY",
    start_date=datetime(2026,1,1), schedule="0 6 * * *", catchup=False,
    default_args=DEFAULT_ARGS, max_active_runs=1, tags=["nairawatch","fx","capstone"]
) as dag:
    ingest_task=PythonOperator(task_id="ingest_rates",python_callable=ingest)
    clean_task=PythonOperator(task_id="clean_validate_rates",python_callable=clean_rates)
    load_task=PythonOperator(task_id="load_postgresql",python_callable=load)
    summary_task=PythonOperator(task_id="build_fx_summary",python_callable=summarize)
    ingest_task >> clean_task >> load_task >> summary_task
