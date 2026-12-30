"""Standard raw record shared by every data source."""

import hashlib
import json
from datetime import UTC, datetime
from enum import StrEnum
from typing import Annotated, Self
from uuid import UUID

from pydantic import (
    AfterValidator,
    AwareDatetime,
    BaseModel,
    ConfigDict,
    Field,
    JsonValue,
    model_validator,
)


def _to_utc(value: datetime) -> datetime:
    return value.astimezone(UTC)


UtcDatetime = Annotated[AwareDatetime, AfterValidator(_to_utc)]
Payload = dict[str, JsonValue]


class SourceType(StrEnum):
    """Kinds of source record the platform can ingest."""

    REPOSITORY = "github_repository"
    COMMIT = "github_commit"
    PULL_REQUEST = "github_pull_request"
    ISSUE = "github_issue"
    DOCUMENT = "document"
    TASK = "task"


def hash_payload(payload: Payload) -> str:
    """Return a SHA-256 fingerprint that ignores key order."""
    canonical = json.dumps(payload, sort_keys=True, separators=(",", ":"))
    return hashlib.sha256(canonical.encode()).hexdigest()


class RawRecord(BaseModel):
    """One original source record plus where and when it was collected."""

    model_config = ConfigDict(frozen=True, extra="forbid")

    project_id: str = Field(pattern=r"^[a-z0-9]+(-[a-z0-9]+)*$", max_length=64)
    source_type: SourceType
    source_id: str = Field(min_length=1)
    source_url: str | None = None
    source_updated_at: UtcDatetime | None = None
    ingested_at: UtcDatetime
    run_id: UUID
    content_hash: str
    payload: Payload

    @model_validator(mode="after")
    def _check_hash(self) -> Self:
        if self.content_hash != hash_payload(self.payload):
            raise ValueError("content_hash does not match payload")
        return self

    @classmethod
    def create(
        cls,
        *,
        project_id: str,
        source_type: SourceType,
        source_id: str,
        run_id: UUID,
        payload: Payload,
        source_url: str | None = None,
        source_updated_at: datetime | str | None = None,
    ) -> Self:
        """Build a record, adding the ingestion time and content hash."""
        return cls(
            project_id=project_id,
            source_type=source_type,
            source_id=source_id,
            source_url=source_url,
            source_updated_at=source_updated_at,
            ingested_at=datetime.now(UTC),
            run_id=run_id,
            content_hash=hash_payload(payload),
            payload=payload,
        )

    @property
    def key(self) -> tuple[str, str, str]:
        """Identify the source item, whatever its version."""
        return (self.project_id, self.source_type.value, self.source_id)
