"""Tables of the project database."""

from datetime import date, datetime
from typing import Any

from sqlalchemy import (
    ARRAY,
    CheckConstraint,
    DateTime,
    ForeignKey,
    ForeignKeyConstraint,
    Identity,
    Index,
    MetaData,
    Numeric,
    Text,
    UniqueConstraint,
    func,
)
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column

SCHEMA = "core"


class Base(DeclarativeBase):
    """Shared settings: schema, constraint names and column types."""

    metadata = MetaData(
        schema=SCHEMA,
        naming_convention={
            "ix": "ix_%(table_name)s_%(column_0_N_name)s",
            "uq": "uq_%(table_name)s_%(column_0_N_name)s",
            "ck": "ck_%(table_name)s_%(constraint_name)s",
            "fk": "fk_%(table_name)s_%(column_0_N_name)s",
            "pk": "pk_%(table_name)s",
        },
    )
    type_annotation_map = {
        str: Text,
        datetime: DateTime(timezone=True),
        list[str]: ARRAY(Text),
        dict[str, Any]: JSONB,
    }


def one_of(column: str, *values: str) -> CheckConstraint:
    """Allow only the listed values in a text column."""
    allowed = ", ".join(f"'{value}'" for value in values)
    return CheckConstraint(f"{column} IN ({allowed})", name=column)


def developer_link() -> ForeignKeyConstraint:
    """Point (project_id, developer_id) at the developers table."""
    return ForeignKeyConstraint(
        ["project_id", "developer_id"],
        [f"{SCHEMA}.developers.project_id", f"{SCHEMA}.developers.developer_id"],
    )


class Project(Base):
    __tablename__ = "projects"
    __table_args__ = (
        CheckConstraint("project_id ~ '^[a-z0-9]+(-[a-z0-9]+)*$'", name="project_id"),
    )

    project_id: Mapped[str] = mapped_column(primary_key=True)
    name: Mapped[str]
    created_at: Mapped[datetime] = mapped_column(server_default=func.now())


class Imported:
    """Columns shared by every table that is filled from the data lake."""

    project_id: Mapped[str] = mapped_column(
        ForeignKey(f"{SCHEMA}.projects.project_id"), primary_key=True, sort_order=-1
    )
    imported_at: Mapped[datetime] = mapped_column(
        server_default=func.now(), sort_order=1
    )
    removed_at: Mapped[datetime | None] = mapped_column(sort_order=1)


class Developer(Imported, Base):
    __tablename__ = "developers"

    developer_id: Mapped[str] = mapped_column(primary_key=True)
    name: Mapped[str]
    role: Mapped[str | None]
    emails: Mapped[list[str]]
    joined_on: Mapped[date | None]
    left_on: Mapped[date | None]


class Requirement(Imported, Base):
    __tablename__ = "requirements"
    __table_args__ = (
        one_of("priority", "low", "medium", "high"),
        one_of(
            "evidence_status",
            "not_started",
            "in_progress",
            "not_tested",
            "evidence_complete",
            "needs_review",
        ),
    )

    requirement_id: Mapped[str] = mapped_column(primary_key=True)
    title: Mapped[str]
    description: Mapped[str | None]
    acceptance_criteria: Mapped[list[str]]
    priority: Mapped[str]
    owner: Mapped[str | None]
    created_on: Mapped[date]
    changed_on: Mapped[date | None]
    file_path: Mapped[str]
    evidence_status: Mapped[str]
    review_reasons: Mapped[list[str]]
    last_code_at: Mapped[datetime | None]


class Task(Imported, Base):
    __tablename__ = "tasks"
    __table_args__ = (
        developer_link(),
        one_of("priority", "low", "medium", "high"),
        one_of("status", "open", "in_progress", "done"),
    )

    task_id: Mapped[str] = mapped_column(primary_key=True)
    description: Mapped[str | None]
    developer_id: Mapped[str | None]
    priority: Mapped[str]
    status: Mapped[str]
    due_on: Mapped[date | None]


class Commit(Imported, Base):
    __tablename__ = "commits"
    __table_args__ = (
        developer_link(),
        Index(None, "project_id", "authored_at"),
    )

    commit_id: Mapped[str] = mapped_column(primary_key=True)
    title: Mapped[str]
    description: Mapped[str | None]
    author_name: Mapped[str]
    developer_id: Mapped[str | None]
    authored_at: Mapped[datetime]
    is_merge: Mapped[bool]
    additions: Mapped[int]
    deletions: Mapped[int]
    source_url: Mapped[str | None]


class CommitFile(Imported, Base):
    __tablename__ = "commit_files"
    __table_args__ = (
        ForeignKeyConstraint(
            ["project_id", "commit_id"],
            [f"{SCHEMA}.commits.project_id", f"{SCHEMA}.commits.commit_id"],
        ),
        Index(None, "project_id", "file_path"),
    )

    commit_id: Mapped[str] = mapped_column(primary_key=True)
    file_path: Mapped[str] = mapped_column(primary_key=True)
    change_type: Mapped[str]
    additions: Mapped[int]
    deletions: Mapped[int]
    is_test: Mapped[bool]


class PullRequest(Imported, Base):
    __tablename__ = "pull_requests"
    __table_args__ = (one_of("status", "open", "merged", "closed"),)

    pull_request: Mapped[int] = mapped_column(primary_key=True, autoincrement=False)
    title: Mapped[str]
    description: Mapped[str | None]
    status: Mapped[str]
    branch: Mapped[str]
    created_at: Mapped[datetime]
    merged_at: Mapped[datetime | None]
    source_url: Mapped[str | None]


class Issue(Imported, Base):
    __tablename__ = "issues"
    __table_args__ = (one_of("status", "open", "closed"),)

    issue: Mapped[int] = mapped_column(primary_key=True, autoincrement=False)
    title: Mapped[str]
    description: Mapped[str | None]
    status: Mapped[str]
    created_at: Mapped[datetime]
    closed_at: Mapped[datetime | None]
    source_url: Mapped[str | None]


class Document(Imported, Base):
    __tablename__ = "documents"

    file_path: Mapped[str] = mapped_column(primary_key=True)
    format: Mapped[str]
    file_sha256: Mapped[str]
    source_updated_at: Mapped[datetime | None]


class Decision(Imported, Base):
    __tablename__ = "decisions"

    decision_id: Mapped[str] = mapped_column(primary_key=True)
    title: Mapped[str]
    problem: Mapped[str | None]
    decision: Mapped[str | None]
    reason: Mapped[str | None]
    alternative: Mapped[str | None]
    related_file: Mapped[str | None]
    file_path: Mapped[str]


class Relationship(Base):
    """A link between two items, and what people decided about it."""

    __tablename__ = "relationships"
    __table_args__ = (
        UniqueConstraint(
            "project_id",
            "from_type",
            "from_id",
            "relationship_type",
            "to_type",
            "to_id",
            name="uq_relationships_link",
        ),
        one_of("origin", "documented", "suggested", "manual"),
        one_of("verification_status", "unverified", "verified", "rejected"),
        CheckConstraint("confidence BETWEEN 0 AND 1", name="confidence_range"),
        CheckConstraint(
            "(origin = 'suggested') = (confidence IS NOT NULL)",
            name="confidence_only_for_suggestions",
        ),
        CheckConstraint(
            "(verification_status = 'unverified') = (verified_by IS NULL) "
            "AND (verified_by IS NULL) = (verified_at IS NULL)",
            name="decision_has_person_and_time",
        ),
        Index(None, "project_id", "to_type", "to_id"),
    )

    relationship_id: Mapped[int] = mapped_column(
        Identity(always=True), primary_key=True
    )
    project_id: Mapped[str] = mapped_column(ForeignKey(f"{SCHEMA}.projects.project_id"))
    from_type: Mapped[str]
    from_id: Mapped[str]
    relationship_type: Mapped[str]
    to_type: Mapped[str]
    to_id: Mapped[str]
    origin: Mapped[str]
    confidence: Mapped[float | None] = mapped_column(Numeric(4, 3, asdecimal=False))
    verification_status: Mapped[str] = mapped_column(server_default="unverified")
    verified_by: Mapped[str | None]
    verified_at: Mapped[datetime | None]
    created_at: Mapped[datetime] = mapped_column(server_default=func.now())
    updated_at: Mapped[datetime] = mapped_column(server_default=func.now())
    removed_at: Mapped[datetime | None]


class RelationshipEvidence(Base):
    """The text that shows why a link exists."""

    __tablename__ = "relationship_evidence"
    __table_args__ = (
        UniqueConstraint(
            "relationship_id", "place", "excerpt", name="uq_relationship_evidence_text"
        ),
    )

    evidence_id: Mapped[int] = mapped_column(Identity(always=True), primary_key=True)
    relationship_id: Mapped[int] = mapped_column(
        ForeignKey(f"{SCHEMA}.relationships.relationship_id", ondelete="CASCADE")
    )
    place: Mapped[str]
    excerpt: Mapped[str]


class RequirementReview(Base):
    """A person's decision about a requirement. Never changed or deleted."""

    __tablename__ = "requirement_reviews"
    __table_args__ = (
        ForeignKeyConstraint(
            ["project_id", "requirement_id"],
            [
                f"{SCHEMA}.requirements.project_id",
                f"{SCHEMA}.requirements.requirement_id",
            ],
        ),
        one_of("decision", "completed", "not_completed"),
        Index(None, "project_id", "requirement_id", "reviewed_at"),
    )

    review_id: Mapped[int] = mapped_column(Identity(always=True), primary_key=True)
    project_id: Mapped[str]
    requirement_id: Mapped[str]
    decision: Mapped[str]
    reviewed_by: Mapped[str]
    comment: Mapped[str | None]
    reviewed_at: Mapped[datetime] = mapped_column(server_default=func.now())


class AcceptanceCriteriaCheck(Base):
    """One person's verification of one acceptance criterion."""

    __tablename__ = "acceptance_criteria_checks"
    __table_args__ = (
        ForeignKeyConstraint(
            ["project_id", "requirement_id"],
            [
                f"{SCHEMA}.requirements.project_id",
                f"{SCHEMA}.requirements.requirement_id",
            ],
        ),
        one_of("decision", "met", "not_met"),
        Index(None, "project_id", "requirement_id"),
        Index(None, "checked_at"),
    )

    check_id: Mapped[int] = mapped_column(Identity(always=True), primary_key=True)
    project_id: Mapped[str]
    requirement_id: Mapped[str]
    criterion_index: Mapped[int]
    criterion_text: Mapped[str]
    decision: Mapped[str]
    evidence: Mapped[str | None]
    checked_by: Mapped[str]
    checked_at: Mapped[datetime] = mapped_column(server_default=func.now())
    outdated_at: Mapped[datetime | None]


class MissingEvidenceFinding(Base):
    """An automatically detected gap in requirement traceability."""

    __tablename__ = "missing_evidence_findings"
    __table_args__ = (
        ForeignKeyConstraint(
            ["project_id", "requirement_id"],
            [
                f"{SCHEMA}.requirements.project_id",
                f"{SCHEMA}.requirements.requirement_id",
            ],
        ),
        one_of(
            "finding_type",
            "no_implementation",
            "no_test",
            "test_no_result",
            "partial_coverage",
            "unverified_link",
            "conflicting_evidence",
        ),
        one_of("severity", "critical", "high", "medium", "low"),
        Index(None, "project_id", "requirement_id"),
        Index(None, "resolved_at"),
    )

    finding_id: Mapped[int] = mapped_column(Identity(always=True), primary_key=True)
    project_id: Mapped[str]
    requirement_id: Mapped[str]
    finding_type: Mapped[str]
    description: Mapped[str]
    severity: Mapped[str]
    detected_at: Mapped[datetime] = mapped_column(server_default=func.now())
    resolved_at: Mapped[datetime | None]


class ImportRun(Base):
    """One attempt to load a project. Kept even when the load fails."""

    __tablename__ = "import_runs"
    __table_args__ = (
        one_of("status", "running", "succeeded", "failed"),
        CheckConstraint(
            "(status = 'running') = (finished_at IS NULL)", name="finished_has_time"
        ),
        CheckConstraint(
            "(status = 'failed') = (error IS NOT NULL)", name="failed_has_error"
        ),
        Index(None, "project_id", "run_id"),
    )

    run_id: Mapped[int] = mapped_column(Identity(always=True), primary_key=True)
    # Not a foreign key: a first load can fail before the project exists.
    project_id: Mapped[str]
    status: Mapped[str] = mapped_column(server_default="running")
    started_at: Mapped[datetime] = mapped_column(server_default=func.now())
    finished_at: Mapped[datetime | None]
    changes: Mapped[dict[str, Any] | None]
    error: Mapped[str | None]
