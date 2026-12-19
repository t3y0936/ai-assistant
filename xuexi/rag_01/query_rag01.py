import requests
import chromadb

def embed(text: str) -> list[float]:
    r = requests.post(
        "http://127.0.0.1:11434/api/embed",
        json={"model": "bge-m3", "input": text},
        timeout=60,
    )
    r.raise_for_status()
    return r.json()["embeddings"][0]


client = chromadb.PersistentClient(path=r"D:\learn\data\chroma")
collection = client.get_collection("notes")

for q in ["怎么用 Docker 部署", "接口怎么鉴权", "数据库配置在哪"]:
    res = collection.query(query_embeddings=[embed(q)], n_results=3)
    print("=" * 60)
    print("问题:", q)
    for doc, dist in zip(res["documents"][0], res["distances"][0]):
        print(f"  dist={dist:.4f}  {doc[:50].replace(chr(10), ' ')}")