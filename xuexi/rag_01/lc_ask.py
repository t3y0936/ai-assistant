import sys

import requests
from langchain_chroma import Chroma
from langchain_ollama import OllamaEmbeddings

sys.path.insert(0, r"D:\learn\xuexi\rag_01")

emb = OllamaEmbeddings(model="bge-m3", base_url="http://127.0.0.1:11434")
vs = Chroma(
    collection_name="notes",
    persist_directory=r"D:\learn\data\chroma",
    embedding_function=emb,
)

QUESTIONS = [
    "怎么用 Docker 部署这个项目",
    "接口怎么鉴权",
    "这个项目日活用户有多少",
]

for q in QUESTIONS:
    docs = vs.similarity_search(q, k=3)
    context = "\n\n".join(d.page_content for d in docs)
    prompt = f"""根据下面的资料回答问题。资料里没有的内容，就说"资料里没有提到"，不要编造。

    资料：
    {context}

    问题：{q}
    """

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
    print("=" * 40)
    print("问题:", q)
    print("回答:", r.json()["message"]["content"])