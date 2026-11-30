from alembic import context
from sqlalchemy import pool, create_engine

from services.api.app.database import Base, database_url

if context.is_offline_mode():
    context.configure(url=database_url(), target_metadata=Base.metadata, literal_binds=True)
    with context.begin_transaction():
        context.run_migrations()
else:
    def run(connection):
        context.configure(connection=connection, target_metadata=Base.metadata)
        with context.begin_transaction():
            context.run_migrations()
    if context.config.attributes.get("connection") is not None:
        run(context.config.attributes["connection"])
    else:
        engine = create_engine(database_url(), poolclass=pool.NullPool)
        with engine.connect() as connection:
            run(connection)
