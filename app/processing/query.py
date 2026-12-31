"""Run one SQL query against the Silver and Gold tables."""

import argparse

from app.processing.spark import create_spark
from app.processing.tables import DATA


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("sql", help='e.g. "SELECT * FROM silver_tasks"')
    sql = parser.parse_args().sql
    spark = create_spark("query")
    try:
        for log in sorted(DATA.glob("*/*/_delta_log")):
            folder = log.parent
            view = f"{folder.parent.name}_{folder.name}"
            table = spark.read.format("delta").load(str(folder))
            table.createOrReplaceTempView(view)
        spark.sql(sql).show(100, truncate=60)
    finally:
        spark.stop()


if __name__ == "__main__":
    main()
