text = open(r"D:\learn\README.md", encoding="utf-8").read()

paragraphs = text.split("\n\n")
chunks = []
cur = ""
for p in paragraphs:
    if cur and len(cur) + len(p) > 300:
        chunks.append(cur)
        cur = p
    else:
        cur = cur + "\n\n" + p if cur else p
if cur:
    chunks.append(cur)

print("段落数:", len(paragraphs), "→ 切出块数:", len(chunks))
for i, c in enumerate(chunks[:3], start=1):
    print(f"--- 第{i}块 长度{len(c)}")
    print(c[:20], "...", c[-20:])
