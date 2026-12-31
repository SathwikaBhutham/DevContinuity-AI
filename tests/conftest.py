"""Shared test setup."""

import pytest


@pytest.fixture(scope="session")
def spark():
    """Start one small Spark session, with Delta Lake when it is installed."""
    pytest.importorskip("pyspark")
    pytest.importorskip("delta")
    from delta import configure_spark_with_delta_pip
    from pyspark.sql import SparkSession

    def builder():
        return (
            SparkSession.builder.master("local[1]")
            .config("spark.sql.shuffle.partitions", "1")
            .config("spark.sql.session.timeZone", "UTC")
            .config("spark.ui.enabled", "false")
        )

    with_delta = (
        builder()
        .config("spark.databricks.delta.snapshotPartitions", "1")
        .config("spark.sql.extensions", "io.delta.sql.DeltaSparkSessionExtension")
        .config(
            "spark.sql.catalog.spark_catalog",
            "org.apache.spark.sql.delta.catalog.DeltaCatalog",
        )
    )
    try:
        session = configure_spark_with_delta_pip(with_delta).getOrCreate()
    except Exception:  # The Delta files could not be downloaded.
        session = builder().getOrCreate()
    yield session
    session.stop()


@pytest.fixture
def delta_spark(spark):
    """Skip a test when Delta Lake is not available."""
    if "Delta" not in spark.conf.get("spark.sql.extensions", ""):
        pytest.skip("Delta Lake is not available")
    return spark
