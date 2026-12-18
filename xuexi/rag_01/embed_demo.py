import math
import requests



def embed(text:str)->list[float]:
    r=requests.post(
        "http://127.0.0.1:11434/api/embed",
        json={"model":"bge-m3","input":text},
    )
    r.raise_for_status()
    return  r.json()["embeddings"][0]

def cos(a,b):
    dot = sum(x*y for x,y in zip(a,b))
    na = math.sqrt(sum(x*x for x in a))
    nb = math.sqrt(sum(x*x for x in b))
    return dot / (na * nb)

texts = [
    "如何申请退货退款",
    "我买的商品不想要了能退吗",
    "今天天气不错",
]

vs = [embed(t) for t in texts]

print("向量维度:",len(vs[0]))
for i in range(len(texts)):
    for j in range(i+1,len(texts)):
        print(f"{texts[i]})|{texts[j]} -> {cos(vs[i],vs[j]):.4f}")