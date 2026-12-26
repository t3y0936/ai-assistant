import sys

from langchain_chroma import Chroma
from langchain_ollama import OllamaEmbeddings

sys.path.insert(0, r"D:\learn\xuexi\rag_01")
from eval_rag import TESTS

emb = OllamaEmbeddings(model="bge-m3", base_url="http://127.0.0.1:11434")
vs = Chroma(
    collection_name="notes",
    persist_directory=r"D:\learn\data\chroma",
    embedding_function=emb,
)

hits = 0
for q, kw in TESTS:
    docs = vs.similarity_search(q, k=3)
    ok = any(kw.lower() in d.page_content.lower() for d in docs)
    if ok:
        hits += 1
    print(("命中" if ok else "未中"), q, "|", kw)

print(f"\n命中率: {hits}/{len(TESTS)} = {hits / len(TESTS) * 100:.1f}%")