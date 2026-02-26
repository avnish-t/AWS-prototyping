import json
import os
from pathlib import Path
from src.shared.opensearch import os_endpoint, signed_request

def put_index(index_name: str, mapping: dict):
    url = f"{os_endpoint()}/{index_name}"
    try:
        signed_request("PUT", url, mapping)
        print(f"Created: {index_name}")
    except Exception as e:
        msg = str(e)
        if "resource_already_exists_exception" in msg or "already exists" in msg:
            print(f"Exists: {index_name}")
        else:
            raise

def main():
    base = Path(__file__).resolve().parent.parent / "infra" / "opensearch"
    chunk_map = json.loads((base / "chunk_embeddings_index.json").read_text(encoding="utf-8"))
    cache_map = json.loads((base / "mission_cache_index.json").read_text(encoding="utf-8"))

    put_index("chunk_embeddings", chunk_map)
    put_index("mission_cache", cache_map)

if __name__ == "__main__":
    if not os.getenv("OPENSEARCH_ENDPOINT"):
        raise RuntimeError("Set OPENSEARCH_ENDPOINT env var before running this script.")
    main()