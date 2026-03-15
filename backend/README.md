# MetaPlexus Backend

Local-first FastAPI backend for MetaPlexus.

## Run

```bash
cd backend
python -m venv .venv
source .venv/bin/activate
pip install -e .
alembic upgrade head
metaplexus-api
```

Run the worker in a second shell:

```bash
cd backend
source .venv/bin/activate
metaplexus-worker
```

## Seed Data

Create lightweight fixture jobs for local UI work without Docker or Kraken2:

```bash
./myenv/bin/python backend/scripts/seed_jobs.py --mode fixture --replace-existing
```

Create a real completed seed job from the bundled FASTQ pair and Kraken2 database:

```bash
env PATH=/usr/local/bin:/opt/homebrew/bin:/usr/bin:/bin \
  ./myenv/bin/python backend/scripts/seed_jobs.py --mode real --replace-existing
```

`--mode real` requires a running local Docker daemon because it executes `staphb/kraken2:latest`.

## Local QA

Run the fast mock smoke test:

```bash
./myenv/bin/python backend/scripts/run_local_qa.py --mode mock --replace-existing
```

Run the real Kraken2 acceptance workflow against the bundled assets:

```bash
env PATH=/usr/local/bin:/opt/homebrew/bin:/usr/bin:/bin \
  ./myenv/bin/python backend/scripts/run_local_qa.py --mode kraken2 --replace-existing
```
