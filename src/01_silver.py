"""Silver layer: clean the bronze CSV files and write Iceberg tables (Spark, Hadoop catalog on S3).

Run: python src/01_silver.py
Tables: project.silver.results, project.silver.shootouts, project.silver.dq_report
"""
import os
import subprocess
from pyspark.sql import SparkSession, functions as F

BUCKET = os.environ.get("LAB_BUCKET_NAME", os.environ["KUBERNETES_NAMESPACE"])
SINCE = "2000-01-01"


def aws(key):
    """Read a value of the default AWS profile (secrets are never printed)."""
    return subprocess.run(["aws", "configure", "get", key, "--profile", "default"], capture_output=True, text=True).stdout.strip()


endpoint = aws("endpoint_url") or f"https://{os.environ['AWS_S3_ENDPOINT']}"
builder = (
    SparkSession.builder.appName("project-silver").master("local[2]").config("spark.driver.memory", os.environ.get("SPARK_DRIVER_MEM", "550m")).config("spark.sql.shuffle.partitions", "4").config("spark.ui.enabled", "false")
    .config("spark.hadoop.fs.s3a.endpoint", endpoint)
    .config("spark.hadoop.fs.s3a.access.key", aws("aws_access_key_id"))
    .config("spark.hadoop.fs.s3a.secret.key", aws("aws_secret_access_key"))
    .config("spark.hadoop.fs.s3a.session.token", aws("aws_session_token"))
    .config("spark.hadoop.fs.s3a.aws.credentials.provider", "org.apache.hadoop.fs.s3a.TemporaryAWSCredentialsProvider")
    .config("spark.hadoop.fs.s3a.path.style.access", "true")
    .config("spark.hadoop.fs.s3a.impl", "org.apache.hadoop.fs.s3a.S3AFileSystem")
    .config("spark.jars.packages", "org.apache.iceberg:iceberg-spark-runtime-4.1_2.13:1.11.0")
    .config("spark.sql.extensions", "org.apache.iceberg.spark.extensions.IcebergSparkSessionExtensions")
    .config("spark.sql.catalog.project", "org.apache.iceberg.spark.SparkCatalog")
    .config("spark.sql.catalog.project.type", "hadoop")
    .config("spark.sql.catalog.project.warehouse", f"s3a://{BUCKET}/project/warehouse")
)
spark = builder.getOrCreate()
spark.sparkContext.setLogLevel("ERROR")

bronze = f"s3a://{BUCKET}/project/bronze"
raw_r = spark.read.option("header", True).csv(f"{bronze}/results/results.csv")
raw_s = spark.read.option("header", True).csv(f"{bronze}/shootouts/shootouts.csv")

# ---- results ----
r = (raw_r
     .withColumn("match_date", F.to_date("date"))
     .withColumn("home_team", F.trim("home_team")).withColumn("away_team", F.trim("away_team"))
     .withColumn("home_score", F.col("home_score").cast("int")).withColumn("away_score", F.col("away_score").cast("int"))
     .withColumn("neutral", F.upper("neutral") == "TRUE")
     .drop("date"))
n_raw = r.count()
r = r.filter(F.col("match_date") >= F.lit(SINCE))
n_since = r.count()
n_null_score = r.filter(F.col("home_score").isNull() | F.col("away_score").isNull()).count()
r = r.filter(F.col("home_score").isNotNull() & F.col("away_score").isNotNull())
key = ["match_date", "home_team", "away_team"]
n_dup = r.count() - r.dropDuplicates(key).count()
r = r.dropDuplicates(key)
n_big = r.filter((F.col("home_score") > 15) | (F.col("away_score") > 15)).count()
n_same_team = r.filter(F.col("home_team") == F.col("away_team")).count()
n_blank = r.filter((F.col("home_team") == "") | (F.col("away_team") == "")).count()
r = (r.withColumn("result", F.when(F.col("home_score") > F.col("away_score"), "home")
                   .when(F.col("home_score") < F.col("away_score"), "away").otherwise("draw"))
      .withColumn("year", F.year("match_date"))
      .select("match_date", "year", "home_team", "away_team", "home_score", "away_score", "result",
              "tournament", "city", "country", "neutral"))

# ---- shootouts ----
s = (raw_s.withColumn("match_date", F.to_date("date")).drop("date")
     .withColumn("home_team", F.trim("home_team")).withColumn("away_team", F.trim("away_team"))
     .filter(F.col("match_date") >= F.lit(SINCE)))
n_s = s.count()
n_s_nofirst = s.filter(F.col("first_shooter").isNull() | (F.trim("first_shooter") == "")).count()
n_s_badwinner = s.filter((F.col("winner") != F.col("home_team")) & (F.col("winner") != F.col("away_team"))).count()
n_s_orphan = s.join(r, key, "left_anti").count()
n_s_notdraw = s.join(r.filter(F.col("result") != "draw"), key, "inner").count()
s = s.withColumn("first_shooter", F.when(F.trim("first_shooter") == "", None).otherwise(F.col("first_shooter")))

spark.sql("CREATE NAMESPACE IF NOT EXISTS project.silver")
r.writeTo("project.silver.results").createOrReplace()
s.writeTo("project.silver.shootouts").createOrReplace()

rows = [
    ("results rows in bronze (all years)", n_raw),
    (f"results rows kept since {SINCE}", n_since),
    ("rows without score (future or unplayed) removed", n_null_score),
    ("duplicated (date, home, away) removed", n_dup),
    ("scores above 15 goals (kept, to review)", n_big),
    ("home team equals away team", n_same_team),
    ("blank team names", n_blank),
    ("shootouts since 2000", n_s),
    ("shootouts without first_shooter (set to NULL)", n_s_nofirst),
    ("shootouts whose winner is neither team", n_s_badwinner),
    ("shootouts without a matching row in results", n_s_orphan),
    ("shootouts matching a match that was not a draw", n_s_notdraw),
    ("silver.results rows", r.count()),
    ("silver.shootouts rows", s.count()),
]
dq = spark.createDataFrame(rows, ["check", "row_count"])
dq.writeTo("project.silver.dq_report").createOrReplace()
dq.show(30, truncate=False)
spark.sql("SELECT current_timestamp() AS run_at, current_catalog() AS catalog").show(truncate=False)
spark.stop()
