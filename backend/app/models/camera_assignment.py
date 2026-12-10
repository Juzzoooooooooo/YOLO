"""
Persistent camera-to-lane assignment model.

Stores which USB camera index is assigned to which lane so that
assignments survive a backend restart.
"""
from sqlalchemy import Column, Integer, String, Boolean, DateTime
from sqlalchemy.sql import func
from app.core.database import Base


class CameraAssignment(Base):
    """One row = one persisted camera worker assignment."""

    __tablename__ = "camera_assignments"

    # USB camera index (0–7)
    camera_index = Column(Integer, primary_key=True)

    # Lane channel this camera monitors (1–10)
    lane_id = Column(Integer, nullable=False)

    # Human-readable label — optional, set by the user from the UI
    label = Column(String, nullable=True)

    # Whether the assignment should be restored on startup
    active = Column(Boolean, default=True, nullable=False)

    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(
        DateTime(timezone=True),
        server_default=func.now(),
        onupdate=func.now(),
    )
