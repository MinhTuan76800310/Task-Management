from __future__ import annotations

from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

from app.infrastructure.db.models import Base


def make_engine(db_path: str):
    return create_engine(
        f"sqlite:///{db_path}",
        echo=False,
        future=True,
    )


def init_db(db_path: str) -> None:
    Base.metadata.create_all(make_engine(db_path))