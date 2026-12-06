
from contextlib import contextmanager
from urllib.parse import quote, urlencode

from django.conf import settings
from langgraph.checkpoint.postgres import PostgresSaver


def get_database_uri():
    """
    Builds the PostgreSQL connection URI
    using the existing Django database settings.
    """

    db = settings.DATABASES["default"]

    if "postgresql" not in db["ENGINE"]:
        raise RuntimeError("PostgreSQL is required for checkpointing.")

    name = quote(str(db["NAME"]), safe="")
    user = quote(str(db.get("USER") or ""), safe="")
    password = quote(str(db.get("PASSWORD") or ""), safe="")

    host = db.get("HOST") or "localhost"
    port = db.get("PORT") or 5432

    credentials = ""
    if user:
        credentials = user
        if password:
            credentials += f":{password}"
        credentials += "@"

    uri = f"postgresql://{credentials}{host}:{port}/{name}"

    sslmode = db.get("OPTIONS", {}).get("sslmode")
    if sslmode:
        uri += "?" + urlencode({"sslmode": sslmode})

    return uri


@contextmanager
def postgres_checkpointer():
    """
    Creates a PostgreSQL-backed LangGraph checkpointer.
    """

    uri = get_database_uri()

    with PostgresSaver.from_conn_string(uri) as checkpointer:
        # Creates checkpoint tables and applies migrations.
        checkpointer.setup()

        yield checkpointer
