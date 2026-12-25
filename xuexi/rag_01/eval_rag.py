import requests
import chromadb

OLLAMA_URL = "http://127.0.0.1:11434"
EMBED_MODEL = "bge-m3"
CHROMA_PATH = r"D:\learn\data\chroma"

# (问题, 期望出现在前 3 个块里的关键字)
TESTS = [
    ("怎么用 Docker 部署这个项目？", "部署步骤"),
    ("接口怎么鉴权？", "JWT"),
    ("数据库配置在哪？", "DATABASE_URL"),
    ("项目用到哪些技术？", "FastAPI"),
    ("本地怎么运行这个项目？", "uvicorn"),
    ("服务器上怎么更新代码？", "git pull"),
    ("这个项目用的什么数据库？", "MySQL 8.0.46"),
    ("登录成功会返回什么？", "access_token"),
    ("密码是怎么存的？", "bcrypt"),
    ("鉴权用的什么方案？", "HTTPBearer"),
    ("对话列表支持分页吗？", "skip"),
    ("项目用什么做反向代理？", "Nginx"),
    ("服务器是什么配置？", "轻量应用服务器"),
    ("容器用的是什么基础镜像？", "python:3.12-slim"),
    ("为什么容器要用 --network host？", "--network host"),
    ("镜像有多大？", "286MB"),
    ("项目① 怎么启动？", "streamlit run"),
    ("项目① 的对话数据存在哪？", "chats.json"),
    ("怎么防止越权访问别人的对话？", "多用户隔离"),
    ("项目② 支持流式输出吗？", "SSE"),
    ("token 过期了怎么办？", "无刷新令牌"),
    ("怎么修改服务器上的 API Key？", "--env-file"),
    ("容器重建后多久能访问？", "sleep 2"),
    ("有没有自动化部署？", "CI/CD"),
    ("怎么建表？", "python db.py"),
    ("容器叫什么名字？", "ai-api"),
    ("容器怎么设置开机自启？", "unless-stopped"),
    ("怎么查看容器日志？", "docker logs"),
    ("项目里怎么测试接口？", "Swagger"),
    ("项目① 用什么做界面？", "Streamlit"),
]

# 资料里没有的问题：检索阶段先记录，人工/生成阶段再看不编造
OUT_TESTS = [
    "这个项目一天有多少日活用户？",
    "项目每月服务器费用是多少？",
    "项目是谁写的？",
    "项目上线后有多少注册用户？",
    "项目的净利润是多少？",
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


def retrieve(question, k=3):
    res = collection.query(query_embeddings=[embed(question)], n_results=k)
    return res["documents"][0]


def main():
    hits = 0
    for q, kw in TESTS:
        docs = retrieve(q)
        ok = any(kw.lower() in d.lower() for d in docs)
        if ok:
            hits += 1
        print(("命中" if ok else "未中"), q, "|", kw)
        if not ok:
            top = docs[0][:50].replace("\n", " ")
            print("      top1:", top)

    print()
    print(f"命中率：{hits}/{len(TESTS)} = {hits / len(TESTS) * 100:.0f}%")

    print("\n资料里没有的问题（应全部返回“资料里没有提到”）：")
    for q in OUT_TESTS:
        docs = retrieve(q)
        top = docs[0][:40].replace("\n", " ")
        print("  ", q, "→", top)


if __name__ == "__main__":
    main()
