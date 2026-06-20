# Manual End-to-End Test

This guide validates the current local deterministic pipeline.

## 1. Start the API

```powershell
cd D:\project\python-project\ai-agent-factory
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
python scripts/init_db.py
python scripts/seed_patterns.py
uvicorn app.main:app --reload
```

Open:

```text
http://127.0.0.1:8000/docs
http://127.0.0.1:8000/healthz
```

## 2. Run the Demo Pipeline

In another PowerShell terminal:

```powershell
cd D:\project\python-project\ai-agent-factory
.\.venv\Scripts\Activate.ps1
python scripts/run_pipeline.py --bundle-out demo_bundle.zip
```

The script will:

1. Register/login
2. Create a project
3. Upload `tests/samples/sample_brd.md`
4. Run Requirements workflow
5. Approve Requirements
6. Run Planning workflow
7. Approve Planning
8. Run Codegen workflow
9. Download `demo_bundle.zip`
10. Fetch traceability
11. Approve final codegen run

## 3. Inspect the Bundle

```powershell
Expand-Archive .\demo_bundle.zip .\demo_bundle_output -Force
dir .\demo_bundle_output
Get-Content .\demo_bundle_output\MANIFEST.json
```

## 4. Inspect DB

```powershell
python scripts/inspect_db.py
```

## 5. Reset Local Data If Needed

```powershell
python scripts/reset_local_data.py
python scripts/init_db.py
python scripts/seed_patterns.py
```
