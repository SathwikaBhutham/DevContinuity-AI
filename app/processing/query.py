"""Run one SQL query against the Silver and Gold tables."""

import argparse

from app.processing.spark import create_spark
from app.processing.tables import register_views


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("sql", help='e.g. "SELECT * FROM silver_tasks"')
    sql = parser.parse_args().sql
    spark = create_spark("query")
    try:
        register_views(spark)
        spark.sql(sql).show(100, truncate=60)
    finally:
        spark.stop()


if __name__ == "__main__":
    main()
