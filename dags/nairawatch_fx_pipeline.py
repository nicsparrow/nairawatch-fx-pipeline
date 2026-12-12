"""Define the scheduled Airflow workflow for the daily FX pipeline."""

# Import date utilities and the Airflow DAG and Python task classes.
from datetime import datetime, timedelta
from airflow import DAG  # type: ignore[import-not-found]
from airflow.operators.python import PythonOperator  # type: ignore[import-not-found]
# Import each pipeline stage callable in dependency order.
from scripts.ingest import run as ingest
from scripts.clean import clean_rates
from scripts.load import run as load
from scripts.summary import run as summarize

# Set shared task ownership, dependency, retry, and backoff behavior.
DEFAULT_ARGS={"owner":"nicholas","depends_on_past":False,"retries":2,"retry_delay":timedelta(minutes=5)}

# Define the DAG schedule and create the task-group context.
with DAG(
    dag_id="nairawatch_fx_pipeline",
    description="Daily NGN FX pipeline for USD, GBP, EUR and CNY",
    start_date=datetime(2026,1,1), schedule="0 6 * * *", catchup=False,
    default_args=DEFAULT_ARGS, max_active_runs=1, tags=["nairawatch","fx","capstone"]
) as dag:
    # Create task instances for ingestion, cleaning, database loading, and summary refresh.
    ingest_task=PythonOperator(task_id="ingest_rates",python_callable=ingest)
    clean_task=PythonOperator(task_id="clean_validate_rates",python_callable=clean_rates)
    load_task=PythonOperator(task_id="load_postgresql",python_callable=load)
    summary_task=PythonOperator(task_id="build_fx_summary",python_callable=summarize)
    # Set the dependency chain so each stage waits for the preceding stage to finish.
    ingest_task >> clean_task >> load_task >> summary_task
