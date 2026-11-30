"""FastAPI read-only API for the project's generated analysis artifacts."""
import json
from pathlib import Path

import pandas as pd
from fastapi import FastAPI, HTTPException, Query
from fastapi.responses import FileResponse, HTMLResponse, JSONResponse, PlainTextResponse

PROJECT_ROOT = Path(__file__).resolve().parents[2]
TABLES_DIR = PROJECT_ROOT / "reports" / "analysis" / "tables"
CHARTS_DIR = PROJECT_ROOT / "reports" / "analysis" / "charts"
REPORT_PATH = PROJECT_ROOT / "reports" / "analysis" / "analysis_report.md"

TABLES = {
    "dataset_overview": "Rows, columns, missing cells, and duplicate rows by dataset.",
    "quality_checks": "Validation checks on cleaned data.",
    "households_by_poverty": "Household reach and income by poverty category.",
    "households_by_district": "Household reach and income by district.",
    "assistance_by_aid_type": "Delivery counts, value, and verification by aid type.",
    "donations_by_year": "Annual donation totals and donor counts.",
    "donations_by_currency": "Donation totals grouped by original currency.",
    "program_performance": "Program targets, reach, and modeled financial values.",
    "top_20_donors": "Top 20 donor IDs by modeled PKR-equivalent giving.",
}
CHARTS = {
    "assistance_by_type.png", "coverage_by_poverty.png",
    "district_coverage.png", "donations_by_year.png",
}

app = FastAPI(
    title="Pakistan NGO Impact Analysis API",
    description=(
        "Read-only API over generated analysis tables and charts from a synthetic NGO dataset. "
        "Values are educational simulations, not real NGO outcomes."
    ),
    version="1.0.0",
)


@app.get("/", response_class=HTMLResponse, include_in_schema=False)
def home() -> str:
    return """<!doctype html>
<html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>Pakistan NGO Impact Analysis</title>
<style>body{font:16px/1.6 system-ui,sans-serif;max-width:900px;margin:4rem auto;padding:0 1.2rem;color:#18322f}h1{color:#14594e}a{color:#087c68}.grid{display:grid;grid-template-columns:repeat(auto-fit,minmax(220px,1fr));gap:1rem}.card{padding:1rem;border:1px solid #d6e4df;border-radius:12px}.notice{background:#f2f7f5;padding:1rem;border-radius:8px}</style></head>
<body><h1>Pakistan NGO Impact Analysis</h1>
<p>Explore generated analysis summaries from 1.2 million synthetic NGO records.</p>
<p class="notice"><strong>Data note:</strong> These are synthetic educational records, not real beneficiary or donor information, and not evidence of real-world impact.</p>
<div class="grid"><section class="card"><h2>API</h2><p><a href="/docs">Interactive API docs</a></p><p><a href="/api/summary">Summary JSON</a></p><p><a href="/api/report">Analysis report</a></p></section>
<section class="card"><h2>Tables</h2><p><a href="/api/tables">Available tables</a></p><p>Tables are available as paginated JSON from <code>/api/tables/{name}</code>.</p></section>
<section class="card"><h2>Charts</h2><p><a href="/api/charts/coverage_by_poverty.png">Coverage by poverty</a></p><p><a href="/api/charts/assistance_by_type.png">Assistance by type</a></p><p><a href="/api/charts/donations_by_year.png">Donations by year</a></p><p><a href="/api/charts/district_coverage.png">District coverage</a></p></section></div>
</body></html>"""


@app.get("/health", tags=["service"])
def health() -> dict[str, str]:
    return {"status": "ok"}


@app.get("/api/summary", tags=["analysis"])
def summary() -> dict:
    path = TABLES_DIR / "dataset_overview.csv"
    if not path.is_file():
        raise HTTPException(status_code=503, detail="Analysis outputs are missing; run the analysis workflow first.")
    datasets = pd.read_csv(path).to_dict(orient="records")
    return {
        "title": "Pakistan NGO Impact Analysis",
        "data_note": "Synthetic educational data; not real-world NGO evidence.",
        "datasets": json.loads(pd.DataFrame(datasets).to_json(orient="records")),
        "table_count": len(TABLES),
        "chart_count": len(CHARTS),
    }


@app.get("/api/tables", tags=["analysis"])
def list_tables() -> dict[str, str]:
    return TABLES


@app.get("/api/tables/{table_name}", tags=["analysis"])
def get_table(
    table_name: str,
    limit: int = Query(default=100, ge=1, le=1000),
    offset: int = Query(default=0, ge=0),
) -> JSONResponse:
    if table_name not in TABLES:
        raise HTTPException(status_code=404, detail=f"Unknown table. Choose from: {', '.join(TABLES)}")
    path = TABLES_DIR / f"{table_name}.csv"
    if not path.is_file():
        raise HTTPException(status_code=503, detail=f"Analysis table '{table_name}' is missing.")
    frame = pd.read_csv(path, low_memory=False)
    records = json.loads(frame.iloc[offset:offset + limit].to_json(orient="records"))
    return JSONResponse({"table": table_name, "total": len(frame), "limit": limit, "offset": offset, "data": records})


@app.get("/api/report", response_class=PlainTextResponse, tags=["analysis"])
def get_report() -> str:
    if not REPORT_PATH.is_file():
        raise HTTPException(status_code=503, detail="Analysis report is missing; run the analysis workflow first.")
    return REPORT_PATH.read_text(encoding="utf-8")


@app.get("/api/charts/{chart_name}", tags=["charts"])
def get_chart(chart_name: str) -> FileResponse:
    if chart_name not in CHARTS:
        raise HTTPException(status_code=404, detail=f"Unknown chart. Choose from: {', '.join(sorted(CHARTS))}")
    path = CHARTS_DIR / chart_name
    if not path.is_file():
        raise HTTPException(status_code=503, detail=f"Chart '{chart_name}' is missing.")
    return FileResponse(path, media_type="image/png", filename=chart_name)
