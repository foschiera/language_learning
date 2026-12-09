"""Shared fixtures for integration tests using Testcontainers (PostgreSQL + pgvector)."""

from __future__ import annotations

from typing import TYPE_CHECKING

import pytest
from testcontainers.postgres import PostgresContainer

if TYPE_CHECKING:
    from collections.abc import Iterator

PGVECTOR_IMAGE = "pgvector/pgvector:pg16"


@pytest.fixture(scope="session")
def postgres_url() -> Iterator[str]:
    """Spin up an ephemeral PostgreSQL 16 container with pgvector enabled."""
    with PostgresContainer(PGVECTOR_IMAGE) as postgres:
        yield str(postgres.get_connection_url())
