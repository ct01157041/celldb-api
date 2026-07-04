from datetime import datetime
from enum import Enum as PyEnum
from sqlalchemy import String, Integer, Float, ForeignKey, DateTime, Enum, Text, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column, relationship
from app.database import Base


class TaskStatus(str, PyEnum):
    PENDING = "pending"
    RUNNING = "running"
    DONE = "done"
    FAILED = "failed"


class Embryo(Base):
    __tablename__ = "embryos"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    code: Mapped[str] = mapped_column(String(64), unique=True, nullable=False)
    donor_id: Mapped[str] = mapped_column(String(64), nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)
    notes: Mapped[str] = mapped_column(Text, nullable=True)

    # One embryo → one analysis task (enforced by unique constraint below)
    task: Mapped["AnalysisTask"] = relationship("AnalysisTask", back_populates="embryo", uselist=False)


class AnalysisTask(Base):
    __tablename__ = "analysis_tasks"
    __table_args__ = (
        # Core business constraint: one embryo → one task at a time
        UniqueConstraint("embryo_id", name="uq_task_embryo"),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    embryo_id: Mapped[int] = mapped_column(ForeignKey("embryos.id"), nullable=False)
    status: Mapped[TaskStatus] = mapped_column(Enum(TaskStatus), default=TaskStatus.PENDING)
    score: Mapped[float] = mapped_column(Float, nullable=True)
    result_json: Mapped[str] = mapped_column(Text, nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)
    updated_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    embryo: Mapped["Embryo"] = relationship("Embryo", back_populates="task")
