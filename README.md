# NairaWatch FX Rate Pipeline

An individual data-engineering capstone that collects NGN exchange rates for USD, GBP, EUR and CNY, preserves raw responses, cleans and validates daily observations, loads PostgreSQL and answers purchasing-timing questions with SQL.

## Architecture

```text
fawazahmed0 history API ----> raw JSON (Bronze) --\
                                                     > Pandas clean/validate --> PostgreSQL daily_rates --> SQL analysis
ExchangeRate-API latest ----> raw JSON (Bronze) --/                           --> fx_summary
                                      Airflow: ingest -> clean -> load -> summary
                                      Docker Compose: Airflow + separate project/metadata databases
```

## Project structure

```text
nairawatch-fx-pipeline/
├── dags/nairawatch_fx_pipeline.py
├── scripts/{config,ingest,clean,load,summary}.py
├── sql/{schema,analysis}.sql
├── data/{raw,processed}/
├── docs/{CLEANING_RULES.md,screenshots/}
├── tests/test_cleaning_rules.py
├── Dockerfile
├── docker-compose.yml
├── requirements.txt
├── .env.example
└── README.md
```

## Run

1. Install Docker Desktop and Git.
2. Copy the environment file: `cp .env.example .env`.
3. Change `NAIRAWATCH_PASSWORD`, `AIRFLOW_PASSWORD`, and `AIRFLOW_ADMIN_PASSWORD` in `.env`.
4. Start the stack in the background: `docker compose up --build -d`.
5. Run Airflow CLI commands inside the scheduler container, for example: `docker compose exec airflow-scheduler airflow dags list`. The `airflow` executable is installed in the Airflow Docker image, not on the host.
6. Open Airflow at `http://localhost:8080`, sign in with the `.env` admin credentials, enable `nairawatch_fx_pipeline`, and trigger it.
7. Connect to the project database at `localhost:5433` and run `sql/analysis.sql`.
8. Stop with `docker compose down`; use `docker compose down -v` only when you intend to delete database volumes.

## Pipeline behaviour

- 60 calendar days are requested for each of four currencies with timeout, exponential retry and CDN fallback.
- Every successful response is written untouched to a source/date/base path.
- Missing requests are logged in `data/raw/failed_requests.json`.
- The latest endpoint is called once per run and cross-rates are derived for GBP, EUR and CNY.
- Upserts and primary keys make the pipeline safe to re-run.
- Airflow metadata is stored in `postgres_airflow`; business data is stored separately in `postgres_nairawatch`.

See [docs/CLEANING_RULES.md](docs/CLEANING_RULES.md) for all 15 documented rules.

## Evidence to add after running

Place these in `docs/screenshots/`:
- `airflow_success.png`: all four DAG tasks green.
- `table_row_counts.png`: row counts for `raw_rates`, `daily_rates`, and `fx_summary`.

Suggested row-count query:

```sql
SELECT 'raw_rates' table_name, COUNT(*) rows FROM raw_rates
UNION ALL SELECT 'daily_rates', COUNT(*) FROM daily_rates
UNION ALL SELECT 'fx_summary', COUNT(*) FROM fx_summary;
```

## API credit

Historical rates: [fawazahmed0 exchange-api](https://github.com/fawazahmed0/exchange-api). Latest rates: [ExchangeRate-API open endpoint](https://www.exchangerate-api.com/docs/free), with attribution to exchangerate-api.com.

## Individual submission workflow

Use feature branches and conventional commits even though this is an individual project, for example:
- `feat: add historical fx ingestion with fallback`
- `feat: document cleaning and validation rules`
- `feat: add idempotent postgres upserts`
- `docs: add architecture and run instructions`

## Scope

The optional stretch/bonus items are intentionally excluded.
