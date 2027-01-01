"""create project tables"""

import sqlalchemy as sa
from alembic import op

revision = "0001"
down_revision = None
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "projects",
        sa.Column("project_id", sa.Text(), nullable=False),
        sa.Column("name", sa.Text(), nullable=False),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.CheckConstraint(
            "project_id ~ '^[a-z0-9]+(-[a-z0-9]+)*$'",
            name=op.f("ck_projects_project_id"),
        ),
        sa.PrimaryKeyConstraint("project_id", name=op.f("pk_projects")),
        schema="core",
    )
    op.create_table(
        "decisions",
        sa.Column("project_id", sa.Text(), nullable=False),
        sa.Column("decision_id", sa.Text(), nullable=False),
        sa.Column("title", sa.Text(), nullable=False),
        sa.Column("problem", sa.Text(), nullable=True),
        sa.Column("decision", sa.Text(), nullable=True),
        sa.Column("reason", sa.Text(), nullable=True),
        sa.Column("alternative", sa.Text(), nullable=True),
        sa.Column("related_file", sa.Text(), nullable=True),
        sa.Column("file_path", sa.Text(), nullable=False),
        sa.Column(
            "imported_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.Column("removed_at", sa.DateTime(timezone=True), nullable=True),
        sa.ForeignKeyConstraint(
            ["project_id"],
            ["core.projects.project_id"],
            name=op.f("fk_decisions_project_id"),
        ),
        sa.PrimaryKeyConstraint("project_id", "decision_id", name=op.f("pk_decisions")),
        schema="core",
    )
    op.create_table(
        "developers",
        sa.Column("project_id", sa.Text(), nullable=False),
        sa.Column("developer_id", sa.Text(), nullable=False),
        sa.Column("name", sa.Text(), nullable=False),
        sa.Column("role", sa.Text(), nullable=True),
        sa.Column("emails", sa.ARRAY(sa.Text()), nullable=False),
        sa.Column("joined_on", sa.Date(), nullable=True),
        sa.Column("left_on", sa.Date(), nullable=True),
        sa.Column(
            "imported_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.Column("removed_at", sa.DateTime(timezone=True), nullable=True),
        sa.ForeignKeyConstraint(
            ["project_id"],
            ["core.projects.project_id"],
            name=op.f("fk_developers_project_id"),
        ),
        sa.PrimaryKeyConstraint(
            "project_id", "developer_id", name=op.f("pk_developers")
        ),
        schema="core",
    )
    op.create_table(
        "documents",
        sa.Column("project_id", sa.Text(), nullable=False),
        sa.Column("file_path", sa.Text(), nullable=False),
        sa.Column("format", sa.Text(), nullable=False),
        sa.Column("file_sha256", sa.Text(), nullable=False),
        sa.Column("source_updated_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column(
            "imported_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.Column("removed_at", sa.DateTime(timezone=True), nullable=True),
        sa.ForeignKeyConstraint(
            ["project_id"],
            ["core.projects.project_id"],
            name=op.f("fk_documents_project_id"),
        ),
        sa.PrimaryKeyConstraint("project_id", "file_path", name=op.f("pk_documents")),
        schema="core",
    )
    op.create_table(
        "issues",
        sa.Column("project_id", sa.Text(), nullable=False),
        sa.Column("issue", sa.Integer(), autoincrement=False, nullable=False),
        sa.Column("title", sa.Text(), nullable=False),
        sa.Column("description", sa.Text(), nullable=True),
        sa.Column("status", sa.Text(), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("closed_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("source_url", sa.Text(), nullable=True),
        sa.Column(
            "imported_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.Column("removed_at", sa.DateTime(timezone=True), nullable=True),
        sa.CheckConstraint(
            "status IN ('open', 'closed')", name=op.f("ck_issues_status")
        ),
        sa.ForeignKeyConstraint(
            ["project_id"],
            ["core.projects.project_id"],
            name=op.f("fk_issues_project_id"),
        ),
        sa.PrimaryKeyConstraint("project_id", "issue", name=op.f("pk_issues")),
        schema="core",
    )
    op.create_table(
        "pull_requests",
        sa.Column("project_id", sa.Text(), nullable=False),
        sa.Column("pull_request", sa.Integer(), autoincrement=False, nullable=False),
        sa.Column("title", sa.Text(), nullable=False),
        sa.Column("description", sa.Text(), nullable=True),
        sa.Column("status", sa.Text(), nullable=False),
        sa.Column("branch", sa.Text(), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("merged_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("source_url", sa.Text(), nullable=True),
        sa.Column(
            "imported_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.Column("removed_at", sa.DateTime(timezone=True), nullable=True),
        sa.CheckConstraint(
            "status IN ('open', 'merged', 'closed')",
            name=op.f("ck_pull_requests_status"),
        ),
        sa.ForeignKeyConstraint(
            ["project_id"],
            ["core.projects.project_id"],
            name=op.f("fk_pull_requests_project_id"),
        ),
        sa.PrimaryKeyConstraint(
            "project_id", "pull_request", name=op.f("pk_pull_requests")
        ),
        schema="core",
    )
    op.create_table(
        "relationships",
        sa.Column(
            "relationship_id", sa.Integer(), sa.Identity(always=True), nullable=False
        ),
        sa.Column("project_id", sa.Text(), nullable=False),
        sa.Column("from_type", sa.Text(), nullable=False),
        sa.Column("from_id", sa.Text(), nullable=False),
        sa.Column("relationship_type", sa.Text(), nullable=False),
        sa.Column("to_type", sa.Text(), nullable=False),
        sa.Column("to_id", sa.Text(), nullable=False),
        sa.Column("origin", sa.Text(), nullable=False),
        sa.Column(
            "confidence",
            sa.Numeric(precision=4, scale=3, asdecimal=False),
            nullable=True,
        ),
        sa.Column(
            "verification_status",
            sa.Text(),
            server_default="unverified",
            nullable=False,
        ),
        sa.Column("verified_by", sa.Text(), nullable=True),
        sa.Column("verified_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.Column(
            "updated_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.Column("removed_at", sa.DateTime(timezone=True), nullable=True),
        sa.CheckConstraint(
            "(origin = 'suggested') = (confidence IS NOT NULL)",
            name=op.f("ck_relationships_confidence_only_for_suggestions"),
        ),
        sa.CheckConstraint(
            "(verification_status = 'unverified') = (verified_by IS NULL) AND (verified_by IS NULL) = (verified_at IS NULL)",
            name=op.f("ck_relationships_decision_has_person_and_time"),
        ),
        sa.CheckConstraint(
            "origin IN ('documented', 'suggested', 'manual')",
            name=op.f("ck_relationships_origin"),
        ),
        sa.CheckConstraint(
            "verification_status IN ('unverified', 'verified', 'rejected')",
            name=op.f("ck_relationships_verification_status"),
        ),
        sa.CheckConstraint(
            "confidence BETWEEN 0 AND 1", name=op.f("ck_relationships_confidence_range")
        ),
        sa.ForeignKeyConstraint(
            ["project_id"],
            ["core.projects.project_id"],
            name=op.f("fk_relationships_project_id"),
        ),
        sa.PrimaryKeyConstraint("relationship_id", name=op.f("pk_relationships")),
        sa.UniqueConstraint(
            "project_id",
            "from_type",
            "from_id",
            "relationship_type",
            "to_type",
            "to_id",
            name="uq_relationships_link",
        ),
        schema="core",
    )
    op.create_index(
        op.f("ix_relationships_project_id_to_type_to_id"),
        "relationships",
        ["project_id", "to_type", "to_id"],
        unique=False,
        schema="core",
    )
    op.create_table(
        "requirements",
        sa.Column("project_id", sa.Text(), nullable=False),
        sa.Column("requirement_id", sa.Text(), nullable=False),
        sa.Column("title", sa.Text(), nullable=False),
        sa.Column("description", sa.Text(), nullable=True),
        sa.Column("acceptance_criteria", sa.ARRAY(sa.Text()), nullable=False),
        sa.Column("priority", sa.Text(), nullable=False),
        sa.Column("owner", sa.Text(), nullable=True),
        sa.Column("created_on", sa.Date(), nullable=False),
        sa.Column("changed_on", sa.Date(), nullable=True),
        sa.Column("file_path", sa.Text(), nullable=False),
        sa.Column("evidence_status", sa.Text(), nullable=False),
        sa.Column("review_reasons", sa.ARRAY(sa.Text()), nullable=False),
        sa.Column("last_code_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column(
            "imported_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.Column("removed_at", sa.DateTime(timezone=True), nullable=True),
        sa.CheckConstraint(
            "evidence_status IN ('not_started', 'in_progress', 'not_tested', 'evidence_complete', 'needs_review')",
            name=op.f("ck_requirements_evidence_status"),
        ),
        sa.CheckConstraint(
            "priority IN ('low', 'medium', 'high')",
            name=op.f("ck_requirements_priority"),
        ),
        sa.ForeignKeyConstraint(
            ["project_id"],
            ["core.projects.project_id"],
            name=op.f("fk_requirements_project_id"),
        ),
        sa.PrimaryKeyConstraint(
            "project_id", "requirement_id", name=op.f("pk_requirements")
        ),
        schema="core",
    )
    op.create_table(
        "commits",
        sa.Column("project_id", sa.Text(), nullable=False),
        sa.Column("commit_id", sa.Text(), nullable=False),
        sa.Column("title", sa.Text(), nullable=False),
        sa.Column("description", sa.Text(), nullable=True),
        sa.Column("author_name", sa.Text(), nullable=False),
        sa.Column("developer_id", sa.Text(), nullable=True),
        sa.Column("authored_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("is_merge", sa.Boolean(), nullable=False),
        sa.Column("additions", sa.Integer(), nullable=False),
        sa.Column("deletions", sa.Integer(), nullable=False),
        sa.Column("source_url", sa.Text(), nullable=True),
        sa.Column(
            "imported_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.Column("removed_at", sa.DateTime(timezone=True), nullable=True),
        sa.ForeignKeyConstraint(
            ["project_id", "developer_id"],
            ["core.developers.project_id", "core.developers.developer_id"],
            name=op.f("fk_commits_project_id_developer_id"),
        ),
        sa.ForeignKeyConstraint(
            ["project_id"],
            ["core.projects.project_id"],
            name=op.f("fk_commits_project_id"),
        ),
        sa.PrimaryKeyConstraint("project_id", "commit_id", name=op.f("pk_commits")),
        schema="core",
    )
    op.create_index(
        op.f("ix_commits_project_id_authored_at"),
        "commits",
        ["project_id", "authored_at"],
        unique=False,
        schema="core",
    )
    op.create_table(
        "relationship_evidence",
        sa.Column(
            "evidence_id", sa.Integer(), sa.Identity(always=True), nullable=False
        ),
        sa.Column("relationship_id", sa.Integer(), nullable=False),
        sa.Column("place", sa.Text(), nullable=False),
        sa.Column("excerpt", sa.Text(), nullable=False),
        sa.ForeignKeyConstraint(
            ["relationship_id"],
            ["core.relationships.relationship_id"],
            name=op.f("fk_relationship_evidence_relationship_id"),
            ondelete="CASCADE",
        ),
        sa.PrimaryKeyConstraint("evidence_id", name=op.f("pk_relationship_evidence")),
        sa.UniqueConstraint(
            "relationship_id", "place", "excerpt", name="uq_relationship_evidence_text"
        ),
        schema="core",
    )
    op.create_table(
        "requirement_reviews",
        sa.Column("review_id", sa.Integer(), sa.Identity(always=True), nullable=False),
        sa.Column("project_id", sa.Text(), nullable=False),
        sa.Column("requirement_id", sa.Text(), nullable=False),
        sa.Column("decision", sa.Text(), nullable=False),
        sa.Column("reviewed_by", sa.Text(), nullable=False),
        sa.Column("comment", sa.Text(), nullable=True),
        sa.Column(
            "reviewed_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.CheckConstraint(
            "decision IN ('completed', 'not_completed')",
            name=op.f("ck_requirement_reviews_decision"),
        ),
        sa.ForeignKeyConstraint(
            ["project_id", "requirement_id"],
            ["core.requirements.project_id", "core.requirements.requirement_id"],
            name=op.f("fk_requirement_reviews_project_id_requirement_id"),
        ),
        sa.PrimaryKeyConstraint("review_id", name=op.f("pk_requirement_reviews")),
        schema="core",
    )
    op.create_index(
        op.f("ix_requirement_reviews_project_id_requirement_id_reviewed_at"),
        "requirement_reviews",
        ["project_id", "requirement_id", "reviewed_at"],
        unique=False,
        schema="core",
    )
    op.create_table(
        "tasks",
        sa.Column("project_id", sa.Text(), nullable=False),
        sa.Column("task_id", sa.Text(), nullable=False),
        sa.Column("description", sa.Text(), nullable=True),
        sa.Column("developer_id", sa.Text(), nullable=True),
        sa.Column("priority", sa.Text(), nullable=False),
        sa.Column("status", sa.Text(), nullable=False),
        sa.Column("due_on", sa.Date(), nullable=True),
        sa.Column(
            "imported_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.Column("removed_at", sa.DateTime(timezone=True), nullable=True),
        sa.CheckConstraint(
            "priority IN ('low', 'medium', 'high')", name=op.f("ck_tasks_priority")
        ),
        sa.CheckConstraint(
            "status IN ('open', 'in_progress', 'done')", name=op.f("ck_tasks_status")
        ),
        sa.ForeignKeyConstraint(
            ["project_id", "developer_id"],
            ["core.developers.project_id", "core.developers.developer_id"],
            name=op.f("fk_tasks_project_id_developer_id"),
        ),
        sa.ForeignKeyConstraint(
            ["project_id"],
            ["core.projects.project_id"],
            name=op.f("fk_tasks_project_id"),
        ),
        sa.PrimaryKeyConstraint("project_id", "task_id", name=op.f("pk_tasks")),
        schema="core",
    )
    op.create_table(
        "commit_files",
        sa.Column("project_id", sa.Text(), nullable=False),
        sa.Column("commit_id", sa.Text(), nullable=False),
        sa.Column("file_path", sa.Text(), nullable=False),
        sa.Column("change_type", sa.Text(), nullable=False),
        sa.Column("additions", sa.Integer(), nullable=False),
        sa.Column("deletions", sa.Integer(), nullable=False),
        sa.Column("is_test", sa.Boolean(), nullable=False),
        sa.Column(
            "imported_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.Column("removed_at", sa.DateTime(timezone=True), nullable=True),
        sa.ForeignKeyConstraint(
            ["project_id", "commit_id"],
            ["core.commits.project_id", "core.commits.commit_id"],
            name=op.f("fk_commit_files_project_id_commit_id"),
        ),
        sa.ForeignKeyConstraint(
            ["project_id"],
            ["core.projects.project_id"],
            name=op.f("fk_commit_files_project_id"),
        ),
        sa.PrimaryKeyConstraint(
            "project_id", "commit_id", "file_path", name=op.f("pk_commit_files")
        ),
        schema="core",
    )
    op.create_index(
        op.f("ix_commit_files_project_id_file_path"),
        "commit_files",
        ["project_id", "file_path"],
        unique=False,
        schema="core",
    )

    # Reviews are a permanent record: the application may add them, not change them.
    op.execute(
        "REVOKE UPDATE, DELETE ON core.requirement_reviews FROM devcontinuity_app"
    )
    # Only migrations may change the version number.
    op.execute(
        "REVOKE INSERT, UPDATE, DELETE ON core.alembic_version FROM devcontinuity_app"
    )


def downgrade() -> None:
    op.drop_index(
        op.f("ix_commit_files_project_id_file_path"),
        table_name="commit_files",
        schema="core",
    )
    op.drop_table("commit_files", schema="core")
    op.drop_table("tasks", schema="core")
    op.drop_index(
        op.f("ix_requirement_reviews_project_id_requirement_id_reviewed_at"),
        table_name="requirement_reviews",
        schema="core",
    )
    op.drop_table("requirement_reviews", schema="core")
    op.drop_table("relationship_evidence", schema="core")
    op.drop_index(
        op.f("ix_commits_project_id_authored_at"), table_name="commits", schema="core"
    )
    op.drop_table("commits", schema="core")
    op.drop_table("requirements", schema="core")
    op.drop_index(
        op.f("ix_relationships_project_id_to_type_to_id"),
        table_name="relationships",
        schema="core",
    )
    op.drop_table("relationships", schema="core")
    op.drop_table("pull_requests", schema="core")
    op.drop_table("issues", schema="core")
    op.drop_table("documents", schema="core")
    op.drop_table("developers", schema="core")
    op.drop_table("decisions", schema="core")
    op.drop_table("projects", schema="core")
