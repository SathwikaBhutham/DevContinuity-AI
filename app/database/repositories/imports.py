"""Save data from the lake without touching what people decided."""

from collections.abc import Iterable, Sequence
from dataclasses import dataclass
from typing import Any

from sqlalchemy import (
    case,
    delete,
    func,
    inspect,
    literal_column,
    or_,
    select,
    tuple_,
    update,
)
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.orm import Session

from app.database.models import (
    Base,
    Project,
    Relationship,
    RelationshipEvidence,
)
from app.processing.links import Link, Links

Row = dict[str, Any]
LINK_COLUMNS = [getattr(Relationship, name) for name in Link._fields]


@dataclass(frozen=True)
class Changes:
    """How many rows an import changed."""

    added: int = 0
    updated: int = 0
    removed: int = 0


class ImportRepository:
    """Write one project's imported data inside the caller's transaction."""

    def __init__(self, session: Session, project_id: str) -> None:
        self._session = session
        self._project_id = project_id

    def save_project(self, name: str) -> None:
        """Create the project once. Its name is not changed afterwards."""
        values = {"project_id": self._project_id, "name": name}
        self._session.execute(insert(Project).values(values).on_conflict_do_nothing())

    def save_rows(self, model: type[Base], rows: Sequence[Row]) -> Changes:
        """Add new rows, update changed ones and mark missing ones as removed."""
        keys = [column.name for column in inspect(model).primary_key]
        rows = [{"project_id": self._project_id, **row} for row in rows]
        added = updated = 0
        if rows:
            statement = insert(model).values(rows)
            new = statement.excluded
            values = {name: new[name] for name in rows[0] if name not in keys}
            changed = [
                getattr(model, name).is_distinct_from(value)
                for name, value in values.items()
            ]
            result = self._session.execute(
                statement.on_conflict_do_update(
                    index_elements=keys,
                    set_={**values, "imported_at": func.now(), "removed_at": None},
                    where=or_(*changed, model.removed_at.is_not(None)),
                ).returning(literal_column("xmax = 0"))
            )
            is_new = result.scalars().all()
            added, updated = sum(is_new), len(is_new) - sum(is_new)

        columns = [getattr(model, key) for key in keys]
        present = [tuple(row[key] for key in keys) for row in rows]
        removed = self._session.execute(
            update(model)
            .where(
                model.project_id == self._project_id,
                model.removed_at.is_(None),
                tuple_(*columns).not_in(present),
            )
            .values(removed_at=func.now())
        )
        return Changes(added, updated, removed.rowcount)

    def save_links(self, links: Links) -> Changes:
        """Save documented links. People's decisions are never changed."""
        added = updated = 0
        if links:
            statement = insert(Relationship).values(
                [
                    {
                        "project_id": self._project_id,
                        "origin": "documented",
                        **link._asdict(),
                    }
                    for link in links
                ]
            )
            was_suggested = Relationship.origin == "suggested"
            result = self._session.execute(
                statement.on_conflict_do_update(
                    constraint="uq_relationships_link",
                    set_={
                        "origin": case(
                            (was_suggested, "documented"), else_=Relationship.origin
                        ),
                        "confidence": None,
                        "removed_at": None,
                        "updated_at": func.now(),
                    },
                    where=or_(was_suggested, Relationship.removed_at.is_not(None)),
                ).returning(literal_column("xmax = 0"))
            )
            is_new = result.scalars().all()
            added, updated = sum(is_new), len(is_new) - sum(is_new)

        removed = self._session.execute(
            update(Relationship)
            .where(
                Relationship.project_id == self._project_id,
                Relationship.origin == "documented",
                Relationship.removed_at.is_(None),
                tuple_(*LINK_COLUMNS).not_in([tuple(link) for link in links]),
            )
            .values(removed_at=func.now(), updated_at=func.now())
        )
        self._save_evidence(links)
        return Changes(added, updated, removed.rowcount)

    def _save_evidence(self, links: Links) -> None:
        """Make the saved evidence match the evidence just found."""
        found = self._session.execute(
            select(Relationship.relationship_id, *LINK_COLUMNS).where(
                Relationship.project_id == self._project_id,
                Relationship.removed_at.is_(None),
            )
        )
        ids = {Link(*row[1:]): row[0] for row in found}
        rows = [
            (ids[link], evidence.place, evidence.excerpt)
            for link, all_evidence in links.items()
            for evidence in all_evidence
        ]
        imported_ids = [ids[link] for link in links]
        evidence_columns = tuple_(
            RelationshipEvidence.relationship_id,
            RelationshipEvidence.place,
            RelationshipEvidence.excerpt,
        )
        self._session.execute(
            delete(RelationshipEvidence).where(
                RelationshipEvidence.relationship_id.in_(imported_ids),
                evidence_columns.not_in(rows),
            )
        )
        self._insert_evidence(rows)

    def _insert_evidence(self, rows: Iterable[tuple[int, str, str]]) -> None:
        names = ("relationship_id", "place", "excerpt")
        values = [dict(zip(names, row, strict=True)) for row in rows]
        if values:
            self._session.execute(
                insert(RelationshipEvidence).values(values).on_conflict_do_nothing()
            )
