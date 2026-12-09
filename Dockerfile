FROM python:3.12-slim

# 工作目录：容器里的 /app
WORKDIR /app

# 先只拷依赖清单 → 改代码时这一层能命中缓存，不用重装
COPY xuexi/fastapi_01/requirements-api.txt ./requirements-api.txt
RUN pip install --no-cache-dir -r requirements-api.txt \
    -i https://mirrors.cloud.tencent.com/pypi/simple

# 再拷代码（改代码只会从这一层往后重建）
COPY xuexi/fastapi_01/ ./

EXPOSE 8000

CMD ["uvicorn", "main:app", "--host", "0.0.0.0", "--port", "8000"]
