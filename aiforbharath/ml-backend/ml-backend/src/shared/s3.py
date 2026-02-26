import json
import boto3

_s3 = None

def s3():
    global _s3
    if _s3 is None:
        _s3 = boto3.client("s3")
    return _s3

def put_bytes(bucket: str, key: str, data: bytes, content_type: str):
    s3().put_object(
        Bucket=bucket,
        Key=key,
        Body=data,
        ContentType=content_type,
        ServerSideEncryption="AES256"
    )

def put_json(bucket: str, key: str, obj: dict):
    put_bytes(bucket, key, json.dumps(obj, ensure_ascii=False).encode("utf-8"), "application/json")

def get_bytes(bucket: str, key: str) -> bytes:
    r = s3().get_object(Bucket=bucket, Key=key)
    return r["Body"].read()

def get_json(bucket: str, key: str) -> dict:
    return json.loads(get_bytes(bucket, key).decode("utf-8"))