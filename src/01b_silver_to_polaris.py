"""Copy the silver Iceberg tables (Hadoop catalog on S3) into the Polaris REST catalog.

Why: Trino only talks to Polaris (REST). Alexandre's silver tables live in a Hadoop-type
catalog that Trino cannot see, so we rewrite them (CTAS) into Polaris: lk.silver.*.
Run with the venv that matches the Iceberg runtime (see docs/lauris-setup.md)."""
import os
from pyspark.sql import SparkSession

NS = os.environ["KUBERNETES_NAMESPACE"]           # bucket name == Polaris catalog name
S3_ENDPOINT = "https://" + os.environ["AWS_S3_ENDPOINT"]
KEY, SECRET = os.environ["AWS_ACCESS_KEY_ID"], os.environ["AWS_SECRET_ACCESS_KEY"]
TOKEN = os.environ.get("AWS_SESSION_TOKEN", "")
CRED = open(os.path.expanduser("~/work/.polaris_dev_cred")).read().strip()  # written by k8s/polaris-credentials.sh

b = (SparkSession.builder.master("local[2]").appName("silver-to-polaris")
     .config("spark.driver.memory", "800m")
     .config("spark.jars.packages",
             "org.apache.iceberg:iceberg-spark-runtime-4.1_2.13:1.11.0,"
             "org.apache.iceberg:iceberg-aws-bundle:1.11.0,org.apache.hadoop:hadoop-aws:3.4.2")
     .config("spark.sql.extensions", "org.apache.iceberg.spark.extensions.IcebergSparkSessionExtensions")
     # source: Hadoop catalog (Alexandre)
     .config("spark.sql.catalog.project", "org.apache.iceberg.spark.SparkCatalog")
     .config("spark.sql.catalog.project.type", "hadoop")
     .config("spark.sql.catalog.project.warehouse", f"s3a://{NS}/project/warehouse")
     .config("spark.hadoop.fs.s3a.endpoint", S3_ENDPOINT)
     .config("spark.hadoop.fs.s3a.path.style.access", "true")
     .config("spark.hadoop.fs.s3a.aws.credentials.provider",
             "org.apache.hadoop.fs.s3a.TemporaryAWSCredentialsProvider")
     .config("spark.hadoop.fs.s3a.access.key", KEY)
     .config("spark.hadoop.fs.s3a.secret.key", SECRET)
     .config("spark.hadoop.fs.s3a.session.token", TOKEN)
     # target: Polaris REST catalog
     .config("spark.sql.catalog.lk", "org.apache.iceberg.spark.SparkCatalog")
     .config("spark.sql.catalog.lk.type", "rest")
     .config("spark.sql.catalog.lk.uri", "http://polaris:8181/api/catalog")
     .config("spark.sql.catalog.lk.warehouse", NS)
     .config("spark.sql.catalog.lk.credential", CRED)
     .config("spark.sql.catalog.lk.scope", "PRINCIPAL_ROLE:ALL")
     .config("spark.sql.catalog.lk.io-impl", "org.apache.iceberg.aws.s3.S3FileIO")
     .config("spark.sql.catalog.lk.s3.endpoint", S3_ENDPOINT)
     .config("spark.sql.catalog.lk.s3.path-style-access", "true")
     .config("spark.sql.catalog.lk.s3.access-key-id", KEY)
     .config("spark.sql.catalog.lk.s3.secret-access-key", SECRET)
     .config("spark.sql.catalog.lk.s3.session-token", TOKEN)
     .config("spark.sql.catalog.lk.client.region", "us-east-1"))
spark = b.getOrCreate()
spark.sparkContext.setLogLevel("WARN")

spark.sql("CREATE NAMESPACE IF NOT EXISTS lk.silver")
for t in ("results", "shootouts", "dq_report"):
    spark.sql(f"CREATE OR REPLACE TABLE lk.silver.{t} USING iceberg AS SELECT * FROM project.silver.{t}")
    print(t, "->", spark.table(f"lk.silver.{t}").count(), "rows in Polaris")
