"""Persistence: SQLAlchemy 2.0 on PostgreSQL (SQLite in tests)."""

from __future__ import annotations

import json
import os
from collections.abc import Iterator
from contextlib import contextmanager

from sqlalchemy import String, Text, UniqueConstraint, create_engine, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import DeclarativeBase, Mapped, Session, mapped_column, sessionmaker

from app.domain import Category, Template


class Base(DeclarativeBase):
    pass


class TemplateRow(Base):
    __tablename__ = "templates"
    __table_args__ = (UniqueConstraint("name", "language"),)

    id: Mapped[int] = mapped_column(primary_key=True)
    name: Mapped[str] = mapped_column(String(512))
    language: Mapped[str] = mapped_column(String(8))
    category: Mapped[str] = mapped_column(String(20))
    body: Mapped[str] = mapped_column(Text)
    buttons: Mapped[str] = mapped_column(Text, default="[]")

    def to_domain(self) -> Template:
        return Template(
            name=self.name,
            language=self.language,
            category=Category(self.category),
            body=self.body,
            buttons=tuple(json.loads(self.buttons)),
        )


class DuplicateTemplate(Exception):
    pass


class TemplateStore:
    def __init__(self, url: str | None = None) -> None:
        url = url or os.getenv("DATABASE_URL", "sqlite:///./templates.db")
        kwargs = {"connect_args": {"check_same_thread": False}} if url.startswith("sqlite") else {}
        self.engine = create_engine(url, **kwargs)
        Base.metadata.create_all(self.engine)
        self._sessions = sessionmaker(self.engine, expire_on_commit=False)

    @contextmanager
    def _session(self) -> Iterator[Session]:
        with self._sessions() as s, s.begin():
            yield s

    def add(self, t: Template) -> None:
        try:
            with self._session() as s:
                s.add(
                    TemplateRow(
                        name=t.name,
                        language=t.language,
                        category=t.category.value,
                        body=t.body,
                        buttons=json.dumps(list(t.buttons)),
                    )
                )
        except IntegrityError as e:
            raise DuplicateTemplate(f"{t.name}/{t.language} already exists") from e

    def get(self, name: str, language: str) -> Template | None:
        with self._session() as s:
            row = s.scalar(select(TemplateRow).where(TemplateRow.name == name, TemplateRow.language == language))
            return row.to_domain() if row else None

    def list(self, category: Category | None = None) -> list[Template]:
        with self._session() as s:
            q = select(TemplateRow).order_by(TemplateRow.name, TemplateRow.language)
            if category:
                q = q.where(TemplateRow.category == category.value)
            return [r.to_domain() for r in s.scalars(q)]
