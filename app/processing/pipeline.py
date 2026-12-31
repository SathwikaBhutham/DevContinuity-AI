"""Update Silver and Gold when a project's data or rules have changed."""

import argparse
import hashlib
import json
from datetime import UTC, datetime
from pathlib import Path

from app.processing.gold import build_gold
from app.processing.quality import check_silver
from app.processing.silver import build_silver
from app.processing.spark import create_spark
from app.processing.tables import DATA, register_views

CODE = Path(__file__).parent


def fingerprint(project_id: str, developers_file: Path, data: Path = DATA) -> str:
    """Summarize everything the results depend on: data, people and rules."""
    digest = hashlib.sha256()
    for path in sorted((data / "bronze").glob(f"[!_]*/{project_id}/*.jsonl")):
        digest.update(f"{path.parent.parent.name}/{path.name}\n".encode())
    for path in (developers_file, *sorted(CODE.glob("*.py"))):
        digest.update(path.read_bytes())
    return digest.hexdigest()


def run_pipeline(project_id: str, developers_file: Path, force: bool = False) -> int:
    """Rebuild what is out of date. Gold is built only from checked data."""
    state = DATA / "silver" / "_pipeline" / f"{project_id}.json"
    current = fingerprint(project_id, developers_file)
    if not force and state.exists():
        if json.loads(state.read_text(encoding="utf-8"))["fingerprint"] == current:
            print("Nothing has changed since the last run.")
            return 0

    spark = create_spark("pipeline")
    try:
        build_silver(spark, project_id, developers_file)
        if check_silver(spark, project_id):
            print("Stopped: fix the errors above. Gold was not changed.")
            return 1
        register_views(spark, project_id)
        build_gold(spark, project_id)
    finally:
        spark.stop()

    state.parent.mkdir(parents=True, exist_ok=True)
    finished = datetime.now(UTC).isoformat()
    state.write_text(
        json.dumps({"fingerprint": current, "finished_at": finished}), encoding="utf-8"
    )
    print("Finished.")
    return 0


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--project", required=True)
    parser.add_argument("--developers", required=True, type=Path)
    parser.add_argument(
        "--force", action="store_true", help="rebuild even if nothing changed"
    )
    args = parser.parse_args()
    return run_pipeline(args.project, args.developers, args.force)


if __name__ == "__main__":
    raise SystemExit(main())
