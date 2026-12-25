import chromadb
import requests
import sys

sys.path.insert(0, r"D:\learn\xuexi\rag_01")
from eval_rag import TESTS

OLLAMA = "http://127.0.0.1:11434"
client = chromadb.PersistentClient(path=r"D:\learn\data\chroma")
col = client.get_collection("notes")


def embed(t):
    r = requests.post(f"{OLLAMA}/api/embed", json={"model": "bge-m3", "input": t}, timeout=60)
    r.raise_for_status()
    return r.json()["embeddings"][0]


KMAX = 10
results = {k: 0 for k in range(1, KMAX + 1)}
for q, kw in TESTS:
    res = col.query(query_embeddings=[embed(q)], n_results=KMAX)
    docs = res["documents"][0]
    for k in range(1, KMAX + 1):
        if any(kw.lower() in d.lower() for d in docs[:k]):
            results[k] += 1

print("k\t命中数\t命中率")
for k in range(1, KMAX + 1):
    print(f"{k}\t{results[k]}/30\t{results[k]/30*100:.1f}%")