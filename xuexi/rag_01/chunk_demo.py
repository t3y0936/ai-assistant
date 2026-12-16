text = open(r"D:\learn\notes\2026-11-05.md", "r", encoding="utf-8").read()
print("原文长度:",len(text))

size = 300
chunk = [text[i:i+size]for i in range (0,len(text),size)]
print("切出块数:",len(chunk))

for i,c in enumerate(chunk[:3],start=1):
    print(f"---第{i}块 长度{len(c)}")
    print(c[:20])