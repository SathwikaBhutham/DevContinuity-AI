"""add acceptance criteria checks and missing evidence findings"""

import sqlalchemy as sa
from alembic import op

revision = "0003"
down_revision = "0002"
branch_labels = None
depends_on = None


def upgrade() -> None:
    # Acceptance criteria checks: one record per criterion verification
    op.create_table(
        "acceptance_criteria_checks",
        sa.Column("check_id", sa.Integer(), sa.Identity(always=True), nullable=False),
        sa.Column("project_id", sa.Text(), nullable=False),
        sa.Column("requirement_id", sa.Text(), nullable=False),
        sa.Column("criterion_index", sa.Integer(), nullable=False),
        sa.Column("criterion_text", sa.Text(), nullable=False),
        sa.Column("decision", sa.Text(), nullable=False),
        sa.Column("evidence", sa.Text(), nullable=True),
        sa.Column("checked_by", sa.Text(), nullable=False),
        sa.Column(
            "checked_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.Column("outdated_at", sa.DateTime(timezone=True), nullable=True),
        sa.CheckConstraint(
            "decision IN ('met', 'not_met')",
            name=op.f("ck_acceptance_criteria_checks_decision"),
        ),
        sa.ForeignKeyConstraint(
            ["project_id", "requirement_id"],
            ["core.requirements.project_id", "core.requirements.requirement_id"],
            name=op.f("fk_acceptance_criteria_checks_requirement_id"),
        ),
        sa.PrimaryKeyConstraint("check_id", name=op.f("pk_acceptance_criteria_checks")),
        schema="core",
    )
    op.create_index(
        op.f("ix_acceptance_criteria_checks_project_id_requirement_id"),
        "acceptance_criteria_checks",
        ["project_id", "requirement_id"],
        unique=False,
        schema="core",
    )
    op.create_index(
        op.f("ix_acceptance_criteria_checks_checked_at"),
        "acceptance_criteria_checks",
        ["checked_at"],
        unique=False,
        schema="core",
    )

    # Missing evidence findings: one record per detected gap
    op.create_table(
        "missing_evidence_findings",
        sa.Column(
            "finding_id", sa.Integer(), sa.Identity(always=True), nullable=False
        ),
        sa.Column("project_id", sa.Text(), nullable=False),
        sa.Column("requirement_id", sa.Text(), nullable=False),
        sa.Column("finding_type", sa.Text(), nullable=False),
        sa.Column("description", sa.Text(), nullable=False),
        sa.Column("severity", sa.Text(), nullable=False),
        sa.Column(
            "detected_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.Column("resolved_at", sa.DateTime(timezone=True), nullable=True),
        sa.CheckConstraint(
            "finding_type IN ('no_implementation', 'no_test', 'test_no_result', "
            "'partial_coverage', 'unverified_link', 'conflicting_evidence')",
            name=op.f("ck_missing_evidence_findings_finding_type"),
        ),
        sa.CheckConstraint(
            "severity IN ('critical', 'high', 'medium', 'low')",
            name=op.f("ck_missing_evidence_findings_severity"),
        ),
        sa.ForeignKeyConstraint(
            ["project_id", "requirement_id"],
            ["core.requirements.project_id", "core.requirements.requirement_id"],
            name=op.f("fk_missing_evidence_findings_requirement_id"),
        ),
        sa.PrimaryKeyConstraint("finding_id", name=op.f("pk_missing_evidence_findings")),
        schema="core",
    )
    op.create_index(
        op.f("ix_missing_evidence_findings_project_id_requirement_id"),
        "missing_evidence_findings",
        ["project_id", "requirement_id"],
        unique=False,
        schema="core",
    )
    op.create_index(
        op.f("ix_missing_evidence_findings_resolved_at"),
        "missing_evidence_findings",
        ["resolved_at"],
        unique=False,
        schema="core",
    )

    # The application can add and mark findings as resolved, but not delete them.
    op.execute(
        "REVOKE DELETE ON core.acceptance_criteria_checks FROM devcontinuity_app"
    )
    op.execute(
        "REVOKE DELETE ON core.missing_evidence_findings FROM devcontinuity_app"
    )


def downgrade() -> None:
    op.drop_table("missing_evidence_findings", schema="core")
    op.drop_table("acceptance_criteria_checks", schema="core")
