import time
import boto3
from botocore.exceptions import ClientError

_textract = None
_s3 = None

def textract(region_name: str | None = None):
    global _textract
    if _textract is None:
        _textract = boto3.client("textract", region_name=region_name)
    return _textract

def s3(region_name: str | None = None):
    global _s3
    if _s3 is None:
        _s3 = boto3.client("s3", region_name=region_name)
    return _s3

def _extract_with_pypdf(pdf_bytes: bytes) -> str:
    try:
        from pypdf import PdfReader
        import io

        reader = PdfReader(io.BytesIO(pdf_bytes))
        parts = []
        for page in reader.pages:
            t = page.extract_text() or ""
            if t.strip():
                parts.append(t)
        return "\n\n".join(parts).strip()
    except Exception:
        return ""

def extract_text_from_s3_pdf(bucket: str, key: str, region_name: str | None = None) -> str:
    """
    1) Try Textract StartDocumentTextDetection (best for scanned PDFs + images)
    2) If Textract isn't enabled / subscription blocked, fallback to pypdf (works for text-based PDFs)
    """
    # ---- Try Textract first ----
    try:
        start = textract(region_name=region_name).start_document_text_detection(
            DocumentLocation={"S3Object": {"Bucket": bucket, "Name": key}}
        )
        job_id = start["JobId"]

        deadline = time.time() + 280
        next_token = None
        lines = []

        while time.time() < deadline:
            args = {"JobId": job_id}
            if next_token:
                args["NextToken"] = next_token

            r = textract(region_name=region_name).get_document_text_detection(**args)
            status = r["JobStatus"]

            if status == "SUCCEEDED":
                for b in r.get("Blocks", []):
                    if b.get("BlockType") == "LINE" and b.get("Text"):
                        lines.append(b["Text"])
                next_token = r.get("NextToken")
                if not next_token:
                    break

            elif status == "FAILED":
                raise RuntimeError("Textract FAILED")
            else:
                time.sleep(2)

        out = "\n".join(lines).strip()
        if out:
            return out

    except ClientError as e:
        code = e.response.get("Error", {}).get("Code", "")
        # This is exactly what you're seeing:
        # SubscriptionRequiredException: needs a subscription for the service
        if code in ("SubscriptionRequiredException", "AccessDeniedException", "UnrecognizedClientException"):
            pass
        else:
            raise

    # ---- Fallback to pypdf ----
    obj = s3(region_name=region_name).get_object(Bucket=bucket, Key=key)
    pdf_bytes = obj["Body"].read()
    return _extract_with_pypdf(pdf_bytes)