"""File storage on SeaweedFS through its S3 API.

The database keeps only object keys; URLs are presigned on demand.
"""

from typing import BinaryIO
from uuid import uuid4

import boto3
from botocore.config import Config
from starlette.concurrency import run_in_threadpool

from src.config import settings

IMAGE_EXTENSIONS = {"image/jpeg": "jpg", "image/png": "png", "image/webp": "webp"}


def _client(endpoint_url: str):
    return boto3.client(
        "s3",
        endpoint_url=endpoint_url,
        aws_access_key_id=settings.S3_ACCESS_KEY,
        aws_secret_access_key=settings.S3_SECRET_KEY,
        region_name="us-east-1",
        config=Config(signature_version="s3v4", s3={"addressing_style": "path"}),
    )


async def upload_image(file: BinaryIO, content_type: str, folder: str) -> str:
    """Store an image and return its object key."""
    extension = IMAGE_EXTENSIONS.get(content_type)
    if extension is None:
        raise ValueError(f"Unsupported image type: {content_type}")
    key = f"{folder}/{uuid4().hex}.{extension}"
    await run_in_threadpool(
        _client(settings.S3_ENDPOINT_URL).upload_fileobj,
        file,
        settings.S3_BUCKET,
        key,
        ExtraArgs={"ContentType": content_type},
    )
    return key


async def delete_file(key: str) -> None:
    await run_in_threadpool(
        _client(settings.S3_ENDPOINT_URL).delete_object,
        Bucket=settings.S3_BUCKET,
        Key=key,
    )


def file_url(key: str) -> str:
    """Temporary download URL for a stored object."""
    return _client(settings.S3_PUBLIC_ENDPOINT_URL).generate_presigned_url(
        "get_object",
        Params={"Bucket": settings.S3_BUCKET, "Key": key},
        ExpiresIn=settings.S3_URL_EXPIRE_SECONDS,
    )
