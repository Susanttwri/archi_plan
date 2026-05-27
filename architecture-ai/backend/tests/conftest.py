# backend/tests/conftest.py
"""Pytest fixtures for API tests."""

import pytest
import pytest_asyncio

from utils.database import init_db


@pytest_asyncio.fixture(autouse=True)
async def setup_database():
    """Initialize SQLite tables before each test."""
    await init_db()
    yield
