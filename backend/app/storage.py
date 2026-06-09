import io
import json
from minio import Minio
from minio.error import S3Error

from .config import settings


def _public_read_policy(bucket: str) -> str:
    return json.dumps({
        "Version": "2012-10-17",
        "Statement": [{
            "Effect": "Allow",
            "Principal": {"AWS": ["*"]},
            "Action": ["s3:GetObject"],
            "Resource": [f"arn:aws:s3:::{bucket}/*"],
        }],
    })

_client: Minio | None = None


def get_client() -> Minio:
    global _client
    if _client is None:
        _client = Minio(
            settings.minio_endpoint,
            access_key=settings.minio_access_key,
            secret_key=settings.minio_secret_key,
            secure=settings.minio_secure,
        )
    return _client


def ensure_bucket():
    client = get_client()
    try:
        if not client.bucket_exists(settings.minio_bucket):
            client.make_bucket(settings.minio_bucket)
        client.set_bucket_policy(settings.minio_bucket, _public_read_policy(settings.minio_bucket))
    except S3Error as e:
        print(f"[minio] ensure_bucket error: {e}")


def put_object(key: str, data: bytes, content_type: str):
    client = get_client()
    client.put_object(
        settings.minio_bucket,
        key,
        io.BytesIO(data),
        length=len(data),
        content_type=content_type or "application/octet-stream",
    )


def public_url(key: str) -> str:
    base = settings.minio_public_endpoint.rstrip("/")
    return f"{base}/{settings.minio_bucket}/{key}"


def get_object_bytes(key: str) -> bytes:
    client = get_client()
    response = client.get_object(settings.minio_bucket, key)
    try:
        return response.read()
    finally:
        response.close()
        response.release_conn()
