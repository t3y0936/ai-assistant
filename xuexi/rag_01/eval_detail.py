import requests
import chromadb

OLLAMA_URL = "http://127.0.0.1:11434"
EMBED_MODEL = "bge-m3"
CHROMA_PATH = r"D:\learn\data\chroma"

# 你昨天没命中的那 6 条
MISSES = [
    ("数据库配置在哪？", "DATABASE_URL"),
    ("本地怎么运行这个项目？", "uvicorn"),
    ("服务器上怎么更新代码？", "git pull"),
    ("项目① 怎么启动？", "streamlit run"),
    ("有没有自动化部署？", "CI/CD"),
    ("项目里怎么测试接口？", "Swagger"),
]


def embed(text):
    r = requests.post(
        f"{OLLAMA_URL}/api/embed",
        json={"model": EMBED_MODEL, "input": text},
        timeout=60,
    )
    r.raise_for_status()
    return r.json()["embeddings"][0]


client = chromadb.PersistentClient(path=CHROMA_PATH)
collection = client.get_collection("notes")

for q, kw in MISSES:
    res = collection.query(query_embeddings=[embed(q)], n_results=3)
    print("问题：", q, " 期望关键字：", kw)
    for d, dist in zip(res["documents"][0], res["distances"][0]):
        head = d[:40].replace("\n", " ")
        print(f"   {dist:.4f}  {head}")
    print()