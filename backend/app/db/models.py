"""
Database models for CollabCRDT.

Stores:
- Benchmark results for paper
- Document history / snapshots
- Room metadata
- User sessions
"""

from datetime import datetime
from typing import Optional

from sqlalchemy import Column, Integer, String, Float, DateTime, JSON, Text, ForeignKey, Boolean
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.orm import relationship

Base = declarative_base()


class BenchmarkRun(Base):
    """A single benchmark run with all results."""
    __tablename__ = "benchmark_runs"

    id = Column(Integer, primary_key=True)
    run_id = Column(String(36), unique=True, index=True)  # UUID
    environment = Column(String(50))  # "dev", "staging", "prod"
    num_scenarios = Column(Integer)
    num_runs = Column(Integer)
    
    # Aggregate metrics
    overall_precision = Column(Float)
    overall_recall = Column(Float)
    overall_f1 = Column(Float)
    mean_latency_ms = Column(Float)
    p95_latency_ms = Column(Float)
    
    # Full results (JSON)
    scenario_results = Column(JSON)  # List[ScenarioResult]
    latencies = Column(JSON)         # All raw latencies
    
    # Metadata
    created_at = Column(DateTime, default=datetime.utcnow, index=True)
    git_commit = Column(String(40), nullable=True)  # git SHA for reproducibility
    notes = Column(Text, nullable=True)

    def __repr__(self):
        return f"<BenchmarkRun {self.run_id} F1={self.overall_f1:.3f}>"


class DocumentSnapshot(Base):
    """Periodic snapshots of document state for history."""
    __tablename__ = "document_snapshots"

    id = Column(Integer, primary_key=True)
    room_id = Column(String(255), index=True)
    snapshot_id = Column(String(36), unique=True)  # UUID
    
    # Content
    source = Column(Text)  # Python source code
    source_hash = Column(String(64), index=True)  # SHA256
    byte_count = Column(Integer)
    line_count = Column(Integer)
    
    # Conflict data at snapshot time
    conflict_count = Column(Integer, default=0)
    critical_conflict_count = Column(Integer, default=0)
    conflict_types = Column(JSON)  # ["DUPLICATE_DEF", ...]
    
    # Metadata
    created_at = Column(DateTime, default=datetime.utcnow, index=True)
    created_by = Column(String(255), nullable=True)  # username
    comment = Column(Text, nullable=True)  # user-provided note
    
    def __repr__(self):
        return f"<DocumentSnapshot {self.room_id}:{self.snapshot_id}>"


class ConflictEvent(Base):
    """Log of every conflict detected."""
    __tablename__ = "conflict_events"

    id = Column(Integer, primary_key=True)
    room_id = Column(String(255), index=True)
    snapshot_id = Column(String(36), ForeignKey("document_snapshots.snapshot_id"), nullable=True)
    
    conflict_type = Column(String(50), index=True)  # "DUPLICATE_DEF", etc.
    severity = Column(Integer)  # 1=info, 2=warning, 3=critical
    message = Column(Text)
    
    # Span information
    start_row = Column(Integer)
    start_col = Column(Integer)
    end_row = Column(Integer)
    end_col = Column(Integer)
    
    # Metadata
    detected_at = Column(DateTime, default=datetime.utcnow, index=True)
    resolved = Column(Boolean, default=False)
    resolved_at = Column(DateTime, nullable=True)
    
    def __repr__(self):
        return f"<ConflictEvent {self.conflict_type} severity={self.severity}>"


class RoomMetadata(Base):
    """Extended room information."""
    __tablename__ = "room_metadata"

    id = Column(Integer, primary_key=True)
    room_id = Column(String(255), unique=True, index=True)
    
    # Document info
    document_name = Column(String(255))
    description = Column(Text, nullable=True)
    
    # Stats
    total_edits = Column(Integer, default=0)
    total_conflicts = Column(Integer, default=0)
    active_collaborators = Column(Integer, default=0)
    
    # Timestamps
    created_at = Column(DateTime, default=datetime.utcnow, index=True)
    last_edited_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    # Metadata
    is_archived = Column(Boolean, default=False)
    tags = Column(JSON)  # ["research", "demo", ...]
    
    snapshots = relationship("DocumentSnapshot", backref="room")
    conflicts = relationship("ConflictEvent", backref="room")
    
    def __repr__(self):
        return f"<RoomMetadata {self.room_id}>"


class Session(Base):
    """Track active user sessions."""
    __tablename__ = "sessions"

    id = Column(Integer, primary_key=True)
    session_id = Column(String(36), unique=True, index=True)  # UUID
    room_id = Column(String(255), ForeignKey("room_metadata.room_id"))
    
    username = Column(String(255))
    color = Column(String(7))  # hex color
    
    joined_at = Column(DateTime, default=datetime.utcnow, index=True)
    left_at = Column(DateTime, nullable=True)
    
    # Session stats
    edits_made = Column(Integer, default=0)
    conflicts_introduced = Column(Integer, default=0)
    
    def __repr__(self):
        return f"<Session {self.username} in {self.room_id}>"
