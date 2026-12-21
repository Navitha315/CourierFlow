import os
import sqlalchemy as sa

engine = sa.create_engine(os.getenv("DATABASE_URL", "sqlite:///./courierflow.db"))
if engine.dialect.name == "sqlite":
    @sa.event.listens_for(engine, "connect")
    def enable_keys(connection, _):
        connection.execute("PRAGMA foreign_keys=ON")
