import os, json, boto3, logging
from botocore.config import Config

log = logging.getLogger()
log.setLevel(logging.INFO)
ssm = boto3.client("ssm", config=Config(retries={"max_attempts": 3}))
s3 = boto3.client("s3")
ddb = boto3.resource("dynamodb")

BUCKET = os.environ.get("S3_BUCKET")
DDB_TABLE = os.environ.get("DDB_TABLE")


def get_param(name: str, decrypt: bool = True) -> str:
    resp = ssm.get_parameter(Name=name, WithDecryption=decrypt)
    return resp["Parameter"]["Value"]


def put_s3_text(key: str, text: str, content_type="application/json"):
    s3.put_object(
        Bucket=BUCKET, Key=key, Body=text.encode("utf-8"), ContentType=content_type
    )


TABLE = ddb.Table(DDB_TABLE) if DDB_TABLE else None
