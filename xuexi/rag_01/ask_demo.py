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


def retrieve(question: str, k: int = 3) -> list[str]:
    client = chromadb.PersistentClient(path=r"D:\learn\data\chroma")
    collection = client.get_collection("notes")
    res = collection.query(query_embeddings=[embed(question)], n_results=k)
    return res["documents"][0]


def ask(question: str) -> str:
    docs = retrieve(question)
    context = "\n\n".join(docs)
    prompt = f"""根据下面的资料回答问题。资料里没有的内容，就说"资料里没有提到"，不要编造。

资料：
{context}

问题：{question}"""

    r = requests.post(
        "http://127.0.0.1:11434/api/chat",
        json={
            "model": "qwen2.5:3b",
            "messages": [{"role": "user", "content": prompt}],
            "stream": False,
            "options": {"temperature": 0.1},
        },
        timeout=120,
    )
    r.raise_for_status()
    return r.json()["message"]["content"]


for q in [
    "怎么用 Docker 部署这个项目",
    "接口怎么鉴权",
    "这个项目日活用户有多少",
]:
    print("=" * 60)
    print("问:", q)
    print(ask(q))
