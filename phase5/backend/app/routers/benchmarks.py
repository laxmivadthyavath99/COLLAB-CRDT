"""
Benchmarks API router.

Endpoints for running and viewing benchmark results.
"""

import os
from typing import Optional

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.db.session import get_db
from app.services.benchmark_service import (
    run_and_store_benchmark,
    get_latest_benchmark,
    get_benchmarks_by_environment,
    get_benchmark_by_id,
    list_all_benchmarks,
)

router = APIRouter(prefix="/api/benchmarks", tags=["benchmarks"])


@router.post("/run")
async def run_benchmark(
    runs: int = 50,
    environment: Optional[str] = None,
    db: Session = Depends(get_db),
):
    """
    Run benchmark suite and store results.

    Only allowed in development (set ENABLE_BENCHMARK=true in env).
    """
    if not os.getenv("ENABLE_BENCHMARK", "false").lower() == "true":
        raise HTTPException(
            status_code=403,
            detail="Benchmarking disabled in this environment"
        )

    if runs < 1 or runs > 500:
        raise HTTPException(status_code=400, detail="runs must be between 1 and 500")

    env = environment or os.getenv("ENVIRONMENT", "dev")
    
    report = run_and_store_benchmark(
        db=db,
        runs=runs,
        environment=env,
    )
    return report.to_dict()


@router.get("/latest")
async def get_latest(db: Session = Depends(get_db)):
    """Get the most recent benchmark result."""
    bench = get_latest_benchmark(db)
    if not bench:
        raise HTTPException(status_code=404, detail="No benchmarks found")
    return {
        "id": bench.run_id,
        "environment": bench.environment,
        "created_at": bench.created_at.isoformat(),
        "overall_f1": bench.overall_f1,
        "overall_precision": bench.overall_precision,
        "overall_recall": bench.overall_recall,
        "mean_latency_ms": bench.mean_latency_ms,
        "p95_latency_ms": bench.p95_latency_ms,
        "scenario_results": bench.scenario_results,
    }


@router.get("/{environment}")
async def get_by_environment(
    environment: str,
    limit: int = 10,
    db: Session = Depends(get_db),
):
    """Get recent benchmarks for a specific environment."""
    benches = get_benchmarks_by_environment(db, environment, limit=limit)
    return [
        {
            "id": b.run_id,
            "created_at": b.created_at.isoformat(),
            "overall_f1": b.overall_f1,
            "mean_latency_ms": b.mean_latency_ms,
        }
        for b in benches
    ]


@router.get("/detail/{run_id}")
async def get_detail(run_id: str, db: Session = Depends(get_db)):
    """Get full details of a specific benchmark run."""
    bench = get_benchmark_by_id(db, run_id)
    if not bench:
        raise HTTPException(status_code=404, detail=f"Benchmark {run_id} not found")
    
    return {
        "id": bench.run_id,
        "environment": bench.environment,
        "created_at": bench.created_at.isoformat(),
        "git_commit": bench.git_commit,
        "notes": bench.notes,
        "num_runs": bench.num_runs,
        "num_scenarios": bench.num_scenarios,
        "overall_f1": bench.overall_f1,
        "overall_precision": bench.overall_precision,
        "overall_recall": bench.overall_recall,
        "mean_latency_ms": bench.mean_latency_ms,
        "p95_latency_ms": bench.p95_latency_ms,
        "scenario_results": bench.scenario_results,
        "latencies": bench.latencies,
    }


@router.get("/")
async def list_benchmarks(limit: int = 50, db: Session = Depends(get_db)):
    """List all benchmarks."""
    benches = list_all_benchmarks(db, limit=limit)
    return [
        {
            "id": b.run_id,
            "environment": b.environment,
            "created_at": b.created_at.isoformat(),
            "overall_f1": b.overall_f1,
            "mean_latency_ms": b.mean_latency_ms,
        }
        for b in benches
    ]
