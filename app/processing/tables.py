"""Read Bronze records and write Delta tables."""

from pyspark.sql import DataFrame, SparkSession, Window
from pyspark.sql import functions as F

from app.config import PROJECT_ROOT
from app.ingestion.records import SourceType

DATA = PROJECT_ROOT / "data"


def read_latest(
    spark: SparkSession, project_id: str, source_type: SourceType, payload: str
) -> DataFrame:
    """Return the newest version of every Bronze item of one type."""
    schema = (
        "project_id STRING, source_id STRING, source_url STRING, "
        f"source_updated_at TIMESTAMP, ingested_at TIMESTAMP, payload {payload}"
    )
    folder = DATA / "bronze" / source_type.value / project_id
    newest_first = Window.partitionBy("project_id", "source_id").orderBy(
        F.desc("ingested_at")
    )
    return (
        spark.read.schema(schema)
        .json(str(folder))
        .withColumn("rank", F.row_number().over(newest_first))
        .filter("rank = 1")
        .drop("rank")
    )


def write_table(table: DataFrame, layer: str, name: str, project_id: str) -> None:
    """Replace one project's rows and leave other projects unchanged."""
    (
        table.write.format("delta")
        .mode("overwrite")
        .option("replaceWhere", f"project_id = '{project_id}'")
        .save(str(DATA / layer / name))
    )


def register_views(spark: SparkSession, project_id: str | None = None) -> None:
    """Make every Delta table available to SQL, e.g. as silver_tasks."""
    for log in sorted(DATA.glob("*/*/_delta_log")):
        folder = log.parent
        table = spark.read.format("delta").load(str(folder))
        if project_id:
            table = table.filter(F.col("project_id") == project_id)
        table.createOrReplaceTempView(f"{folder.parent.name}_{folder.name}")
