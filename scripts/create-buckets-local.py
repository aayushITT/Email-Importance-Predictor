"""Create DVC buckets via S3 API (no minio/mc image). Run after MinIO is up on :9000."""
import os
import sys

try:
    import boto3
    from botocore.exceptions import ClientError
except ImportError:
    print("pip install boto3", file=sys.stderr)
    raise SystemExit(1)

ENDPOINT = os.environ.get("MINIO_ENDPOINT", "http://127.0.0.1:9000")
ACCESS = os.environ.get("MINIO_ROOT_USER", "minioadmin")
SECRET = os.environ.get("MINIO_ROOT_PASSWORD", "minioadmin-change-me")
BUCKETS = ("dvc-data", "mlflow-artifacts")

client = boto3.client(
    "s3",
    endpoint_url=ENDPOINT,
    aws_access_key_id=ACCESS,
    aws_secret_access_key=SECRET,
    region_name="us-east-1",
)

for name in BUCKETS:
    try:
        client.create_bucket(Bucket=name)
        print("created", name)
    except ClientError as e:
        if e.response["Error"]["Code"] in ("BucketAlreadyOwnedByYou", "BucketAlreadyExists"):
            print("exists", name)
        else:
            raise

print("buckets:", [b["Name"] for b in client.list_buckets().get("Buckets", [])])