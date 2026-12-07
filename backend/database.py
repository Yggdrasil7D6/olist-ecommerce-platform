from contextlib import closing, contextmanager
from typing import Iterator

import psycopg2
from fastapi import HTTPException
from psycopg2.extras import RealDictCursor


# PostgreSQL text values cannot contain U+0000.
POSTGRES_TEXT_PATTERN = r"^[^\x00]*$"


@contextmanager
def read_cursor() -> Iterator[RealDictCursor]:
    try:
        # libpq uses the same PG* settings and password file as the import script.
        with closing(psycopg2.connect(connect_timeout=5)) as connection:
            connection.set_session(readonly=True, isolation_level="REPEATABLE READ")
            with connection, connection.cursor(cursor_factory=RealDictCursor) as cursor:
                yield cursor
    except psycopg2.OperationalError as error:
        raise HTTPException(status_code=503, detail="The database is temporarily unavailable.") from error
