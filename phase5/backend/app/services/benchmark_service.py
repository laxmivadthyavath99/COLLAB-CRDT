"""
Benchmarking service with database persistence.

Runs benchmarks and stores results for dashboard visualization.
"""

import uuid
from datetime import datetime
from typing import Optional

from sqlalchemy.orm import Session

from app.crdt_engine.benchmarks import run_benchmarks, BenchmarkReport
from app.db.models import BenchmarkRun


def run_and_store_benchmark(
    db: Session,
    runs: int = 50,
    environment: str = "dev",
    git_commit: Optional[str] = None,
    notes: Optional[str] = None,
) -> BenchmarkReport:
    """
    Run benchmarks and store results in database.

    Args:
        db: Database session
        runs: Number of benchmark repetitions
        environment: "dev", "staging", or "prod"
        git_commit: Git SHA for reproducibility
        notes: Optional notes about the run

    Returns:
        BenchmarkReport with all results
    """
    # Run benchmarks
    report = run_benchmarks(runs=runs)

    # Store in database
    run_id = str(uuid.uuid4())
    benchmark_run = BenchmarkRun(
        run_id=run_id,
        environment=environment,
        num_scenarios=len(report.scenario_results),
        num_runs=runs,
        overall_precision=report.overall_precision,
        overall_recall=report.overall_recall,
        overall_f1=report.overall_f1,
        mean_latency_ms=report.mean_latency,
        p95_latency_ms=report.p95_latency,
        scenario_results=[r.to_dict() for r in report.scenario_results],
        latencies=report.latencies_ms,
        git_commit=git_commit,
        notes=notes,
    )
    db.add(benchmark_run)
    db.commit()
    db.refresh(benchmark_run)

    return report


def get_latest_benchmark(db: Session) -> Optional[BenchmarkRun]:
    """Get the most recent benchmark run."""
    return db.query(BenchmarkRun).order_by(BenchmarkRun.created_at.desc()).first()


def get_benchmarks_by_environment(
    db: Session, environment: str, limit: int = 10
) -> list[BenchmarkRun]:
    """Get recent benchmarks for a specific environment."""
    return (
        db.query(BenchmarkRun)
        .filter(BenchmarkRun.environment == environment)
        .order_by(BenchmarkRun.created_at.desc())
        .limit(limit)
        .all()
    )


def get_benchmark_by_id(db: Session, run_id: str) -> Optional[BenchmarkRun]:
    """Get a specific benchmark run."""
    return db.query(BenchmarkRun).filter(BenchmarkRun.run_id == run_id).first()


def list_all_benchmarks(db: Session, limit: int = 50) -> list[BenchmarkRun]:
    """List all benchmark runs, newest first."""
    return (
        db.query(BenchmarkRun)
        .order_by(BenchmarkRun.created_at.desc())
        .limit(limit)
        .all()
    )
