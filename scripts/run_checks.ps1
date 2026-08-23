$ErrorActionPreference = "Stop"
Set-Location $PSScriptRoot\..
docker compose up -d --wait
python -m pip install -r requirements.txt
python -m app.seed
python scripts\eval.py
python -m pytest -q
