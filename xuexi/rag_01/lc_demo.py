from langchain_chroma import Chroma
from langchain_ollama import OllamaEmbeddings

emb = OllamaEmbeddings(model="bge-m3", base_url="http://127.0.0.1:11434")
vs = Chroma(
    collection_name="notes",
    persist_directory=r"D:\learn\data\chroma",
    embedding_function=emb,
)

docs = vs.similarity_search("怎么用 Docker 部署", k=3)
for d in docs:
    print(d.page_content[:60].replace("\n", " "))