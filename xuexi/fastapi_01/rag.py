import os

OLLAMA_URL = os.environ.get("OLLAMA_URL", "http://127.0.0.1:11434")
EMBED_MODEL = os.environ.get("EMBED_MODEL", "bge-m3")
CHROMA_PATH = os.environ.get("CHROMA_PATH", r"D:\learn\data\chroma")

_client = None


def _get_collection():
    import chromadb
    global _client
    if _client is None:
        _client = chromadb.PersistentClient(path=CHROMA_PATH)
    return _client.get_collection("notes")


def embed(text: str) -> list[float]:
    import requests
    r = requests.post(
        f"{OLLAMA_URL}/api/embed",
        json={"model": EMBED_MODEL, "input": text},
        timeout=60,
    )
    r.raise_for_status()
    return r.json()["embeddings"][0]


def retrieve(question: str, k: int = 3) -> list[str]:
    res = _get_collection().query(
        query_embeddings=[embed(question)], n_results=k
    )
    return res["documents"][0]