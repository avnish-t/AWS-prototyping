import os

def env(name: str, default: str | None = None) -> str:
    v = os.getenv(name)
    if v is None:
        if default is None:
            raise RuntimeError(f"Missing env var: {name}")
        return default
    return v

AWS_REGION = os.getenv("AWS_REGION", "us-east-1")
BEDROCK_REGION = os.getenv("BEDROCK_REGION", "us-east-1")

BEDROCK_TITAN_EMBED_MODEL_ID = os.getenv("BEDROCK_TITAN_EMBED_MODEL_ID", "amazon.titan-embed-text-v2:0")
BEDROCK_CLAUDE_MODEL_ID = env("BEDROCK_CLAUDE_MODEL_ID")  # Inference profile ARN

TRANSLATION_PROVIDER = os.getenv("TRANSLATION_PROVIDER", "claude").lower()

VECTOR_BACKEND = os.getenv("VECTOR_BACKEND", "ddb_cosine").lower()  # ddb_cosine | opensearch
RETRIEVAL_TOPK = int(os.getenv("RETRIEVAL_TOPK", "10"))
RETRIEVAL_THRESHOLD = float(os.getenv("RETRIEVAL_THRESHOLD", "0.65"))
CACHE_SIM_THRESHOLD = float(os.getenv("CACHE_SIM_THRESHOLD", "0.70"))

OPENSEARCH_ENDPOINT = os.getenv("OPENSEARCH_ENDPOINT", "").strip()
OPENSEARCH_REGION = os.getenv("OPENSEARCH_REGION", AWS_REGION)

OS_INDEX_CHUNKS = os.getenv("OS_INDEX_CHUNKS", "chunk_embeddings")
OS_INDEX_CACHE = os.getenv("OS_INDEX_CACHE", "mission_cache")