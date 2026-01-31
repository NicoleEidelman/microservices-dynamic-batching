import os
import sys
from alembic import context
from sqlalchemy import engine_from_config, pool

# Add common to path
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', '..'))

from common.models import Base

target_metadata = Base.metadata

def get_url() -> str:
    url = os.environ["DATABASE_URL"]
    # Migrations use sync driver
    return url.replace("postgresql+asyncpg", "postgresql+psycopg")

def run_migrations_offline():
    context.configure(
        url=get_url(),
        target_metadata=target_metadata,
        literal_binds=True,
    )
    with context.begin_transaction():
        context.run_migrations()

def run_migrations_online():
    cfg = {"sqlalchemy.url": get_url()}
    connectable = engine_from_config(
        cfg,
        prefix="sqlalchemy.",
        poolclass=pool.NullPool,
    )
    with connectable.connect() as connection:
        context.configure(connection=connection, target_metadata=target_metadata)
        with context.begin_transaction():
            context.run_migrations()

if context.is_offline_mode():
    run_migrations_offline()
else:
    run_migrations_online()