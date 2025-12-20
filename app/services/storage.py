# app/services/storage.py
import boto3
import os
from botocore.exceptions import ClientError
from urllib.parse import quote_plus
import time

S3_BUCKET = os.environ["S3_BUCKET"]
S3_REGION = os.environ.get("S3_REGION", "us-east-1")

s3 = boto3.client(
    "s3",
    aws_access_key_id=os.environ["AWS_ACCESS_KEY_ID"],
    aws_secret_access_key=os.environ["AWS_SECRET_ACCESS_KEY"],
    region_name=S3_REGION,
)

def upload_to_s3_signed(local_path: str, expires_in: int = 3600) -> str:
    """
    Upload local file to S3 and return a signed URL valid for expires_in seconds
    """
    filename = quote_plus(local_path.split("/")[-1])
    key = f"tts/{int(time.time())}_{filename}"

    # Upload
    s3.upload_file(local_path, S3_BUCKET, key, ExtraArgs={"ACL": "private", "ContentType": "audio/mpeg"})

    # Generate signed URL
    try:
        url = s3.generate_presigned_url(
            "get_object",
            Params={"Bucket": S3_BUCKET, "Key": key},
            ExpiresIn=expires_in
        )
        return url
    except ClientError as e:
        raise RuntimeError(f"S3 presigned URL failed: {e}")
