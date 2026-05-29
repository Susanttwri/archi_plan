# backend/utils/database.py
# Purpose: SQLite session and history management (async SQLAlchemy)
# Author: ArchVastu Team | Date: 2026-05-27

"""Async SQLite database for generation history."""

from __future__ import annotations

import json
import os
from datetime import datetime, timezone
from typing import Any, Dict, List, Optional

from sqlalchemy import Column, DateTime, Float, Integer, String, Text, delete, select, text, update
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine
from sqlalchemy.orm import declarative_base, sessionmaker

from models.schemas import HistoryEntry

DATABASE_URL = os.getenv("DATABASE_URL", "sqlite+aiosqlite:///./archvastu.db")

Base = declarative_base()
engine = create_async_engine(DATABASE_URL, echo=False)
AsyncSessionLocal = async_sessionmaker(engine, class_=AsyncSession, expire_on_commit=False)


class HistoryRecord(Base):
    """ORM model for generation history."""

    __tablename__ = "history"

    id = Column(Integer, primary_key=True, autoincrement=True)
    name = Column(String, nullable=True)
    input_text = Column(Text, nullable=False)
    constraints_json = Column(Text, nullable=False)
    vastu_score = Column(Integer, nullable=True)
    cost_total = Column(Float, nullable=True)
    svg_preview = Column(Text, nullable=True)
    created_at = Column(DateTime, default=lambda: datetime.now(timezone.utc))


async def init_db() -> None:
    """Create database tables if they do not exist, and run light migrations."""
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
        # Lightweight migration: add `name` column to pre-existing DBs.
        try:
            await conn.execute(text("ALTER TABLE history ADD COLUMN name VARCHAR"))
        except Exception:
            pass  # column already exists


async def save_history(
    input_text: str,
    constraints: Dict[str, Any],
    vastu_score: Optional[int] = None,
    cost_total: Optional[float] = None,
    svg_preview: Optional[str] = None,
    name: Optional[str] = None,
) -> int:
    """
    Persist a generation record.

    Returns:
        New record ID
    """
    async with AsyncSessionLocal() as session:
        record = HistoryRecord(
            name=name,
            input_text=input_text,
            constraints_json=json.dumps(constraints),
            vastu_score=vastu_score,
            cost_total=cost_total,
            svg_preview=svg_preview[:500] if svg_preview else None,
        )
        session.add(record)
        await session.commit()
        await session.refresh(record)
        return record.id


async def rename_history(entry_id: int, name: str) -> bool:
    """Rename a history entry. Returns True if a row was updated."""
    async with AsyncSessionLocal() as session:
        result = await session.execute(
            update(HistoryRecord).where(HistoryRecord.id == entry_id).values(name=name)
        )
        await session.commit()
        return result.rowcount > 0


async def get_history(limit: int = 20) -> List[HistoryEntry]:
    """Fetch recent history entries."""
    async with AsyncSessionLocal() as session:
        result = await session.execute(
            select(HistoryRecord).order_by(HistoryRecord.created_at.desc()).limit(limit)
        )
        rows = result.scalars().all()
        entries = []
        for row in rows:
            entries.append(HistoryEntry(
                id=row.id,
                name=row.name,
                input_text=row.input_text,
                constraints_json=json.loads(row.constraints_json),
                vastu_score=row.vastu_score,
                cost_total=row.cost_total,
                created_at=row.created_at.isoformat() if row.created_at else "",
            ))
        return entries


async def delete_history(entry_id: int) -> bool:
    """Delete a history entry by ID. Returns True if deleted."""
    async with AsyncSessionLocal() as session:
        result = await session.execute(delete(HistoryRecord).where(HistoryRecord.id == entry_id))
        await session.commit()
        return result.rowcount > 0
