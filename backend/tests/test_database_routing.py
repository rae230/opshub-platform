from unittest.mock import MagicMock

import pytest
from fastapi import HTTPException
from pydantic import ValidationError
from sqlalchemy import exc, text

from app.core.config import Settings
from app.db.database import SessionLocal, check_writer
from app.main import ready


def test_duplicate_or_ambiguous_database_hosts():
    with pytest.raises(ValidationError):
        Settings(POSTGRES_HOST="db", POSTGRES_ALTERNATE_HOST="DB", POSTGRES_PORT=5432)
    with pytest.raises(ValidationError):
        Settings(POSTGRES_ALTERNATE_HOST="node1,node2")
    assert Settings(POSTGRES_ALTERNATE_HOST="standby").POSTGRES_ALTERNATE_PORT == 5432


def test_read_only_transaction_is_not_ready():
    with SessionLocal.begin() as db:
        db.execute(text("SET TRANSACTION READ ONLY"))
        with pytest.raises(HTTPException) as error:
            ready(db)
        assert error.value.status_code == 503


def test_pool_discards_demoted_connection():
    connection = MagicMock()
    cursor = connection.cursor.return_value.__enter__.return_value
    cursor.fetchone.return_value = (False,)
    with pytest.raises(exc.DisconnectionError):
        check_writer(connection, None, None)
    cursor.fetchone.return_value = (True,)
    check_writer(connection, None, None)
