from fastapi import APIRouter, HTTPException
from pydantic import BaseModel
from typing import Optional

from app.crdt_engine.conflict_detector import analyse_merged_source
from app.crdt_engine.benchmarks import run_benchmarks

router = APIRouter(prefix="/api/analysis", tags=["analysis"])


class AnalyseRequest(BaseModel):
    source: str
    room_id: Optional[str] = None


@router.post("/")
async def analyse_source(body: AnalyseRequest):
    """
    Analyse Python source for AST-level conflicts after CRDT merge.

    Called by the frontend after every significant document change
    (debounced to ~500ms).  Returns a list of ConflictReports with
    span information for inline editor squiggles.
    """
    if len(body.source) > 500_000:
        raise HTTPException(status_code=413, detail="Source too large (max 500KB)")

    result = analyse_merged_source(body.source)
    return result.to_dict()


@router.get("/benchmark")
async def run_benchmark(runs: int = 50):
    """
    Run the conflict-detection benchmark suite.

    Returns precision, recall, F1 and latency stats across all
    built-in conflict scenarios.  Used to generate Table 1 in the paper.
    """
    if runs < 1 or runs > 500:
        raise HTTPException(status_code=400, detail="runs must be between 1 and 500")

    report = run_benchmarks(runs=runs)
    return report.to_dict()
