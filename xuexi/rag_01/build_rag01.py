import requests
import chromadb

def embed(text:str) -> list[float]:
    r = requests.post(
        "http://127.0.0.1:11434/api/embed",
        json={"model":"bge-m3","input": text},
        timeout=60,
    )
    r.raise_for_status()
    return r.json()["embeddings"][0]

text = open(r"D:\learn\README.md",encoding="utf-8").read()
paragraphs = text.split("\n\n")
chunks,cur = [],""
for p in paragraphs:
    if cur and len(cur) + len(p) > 300:
        chunks.append(cur)
        cur = p
    else:
        cur += "\n\n" + p if cur else p
if cur:
    chunks.append(cur)


vectors = [embed(c) for c in chunks]


client = chromadb.PersistentClient(path=r"D:\learn\data\chroma")
collection = client.get_or_create_collection(
    name="notes",
    metadata={"hnsw:space": "cosine"},
)
collection.add(
    ids=[f"readme-{i}" for i in range(len(chunks))],
    documents= chunks,
    embeddings= vectors,
)
print("入库块数:",len(chunks))
print("集合里现有:",collection.count())