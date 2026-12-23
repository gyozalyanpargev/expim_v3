# EXPIM Analytics, отдельный проект с нуля

Prototyping task: financial analytics with FIFO, purchases, sales, expenses, filters and working UI. Unrelated to CheckStock.

## Windows 11 / PowerShell

```powershell
cd expim_new_project
py -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe -m uvicorn app.main:app --reload
```
Then open http://127.0.0.1:8000 . SQLite is initialized automatically with the assignment's example data. Tests:
```powershell
.\.venv\Scripts\python.exe -m pytest -q
```

Initial demo data dates are taken as 2026-12-01 etc. because the source did not specify year. Expenses mapped to their example sales. For schema and limitations see architecture.md; SQL example in report.sql.
