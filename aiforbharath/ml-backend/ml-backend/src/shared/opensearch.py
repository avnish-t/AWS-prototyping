import json
import boto3
import requests
from botocore.auth import SigV4Auth
from botocore.awsrequest import AWSRequest
from .config import OPENSEARCH_ENDPOINT, OPENSEARCH_REGION

def os_endpoint() -> str:
    if not OPENSEARCH_ENDPOINT:
        raise RuntimeError("OPENSEARCH_ENDPOINT not set")
    return OPENSEARCH_ENDPOINT.rstrip("/")

def signed_request(method: str, url: str, body: dict | None = None):
    session = boto3.Session()
    creds = session.get_credentials()
    if creds is None:
        raise RuntimeError("No AWS credentials found")
    creds = creds.get_frozen_credentials()

    headers = {"Content-Type": "application/json"}
    data = None
    if body is not None:
        data = json.dumps(body).encode("utf-8")

    req = AWSRequest(method=method, url=url, data=data, headers=headers)
    SigV4Auth(creds, "es", OPENSEARCH_REGION).add_auth(req)

    prepared = requests.Request(
        method=method,
        url=url,
        headers=dict(req.headers),
        data=data
    ).prepare()

    resp = requests.Session().send(prepared, timeout=15)
    if resp.status_code >= 300:
        raise RuntimeError(f"OpenSearch {resp.status_code}: {resp.text[:500]}")
    return resp.json() if resp.text else {}

def index_doc(index: str, doc_id: str, payload: dict):
    url = f"{os_endpoint()}/{index}/_doc/{doc_id}"
    return signed_request("PUT", url, payload)

def knn_search(index: str, vector: list[float], k: int, filters: dict | None = None):
    q = {
        "size": k,
        "query": {
            "bool": {
                "filter": [{"term": {fk: fv}} for fk, fv in (filters or {}).items()],
                "must": [{
                    "knn": {"embedding": {"vector": vector, "k": k}}
                }]
            }
        }
    }
    url = f"{os_endpoint()}/{index}/_search"
    return signed_request("POST", url, q)