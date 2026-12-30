from pyspark.sql import SparkSession


def create_spark(app_name: str, log_level: str = "WARN") -> SparkSession:
    """Tạo hoặc lấy lại SparkSession theo cấu hình master của spark-submit."""
    spark = SparkSession.builder.appName(app_name).getOrCreate()
    spark.sparkContext.setLogLevel(log_level)

    print(f"Spark version: {spark.version} | Master: {spark.sparkContext.master}", flush=True)
    return spark
