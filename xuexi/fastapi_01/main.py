from fastapi import FastAPI, Path,Query,Request,Depends,HTTPException
from fastapi.responses import JSONResponse
import time
from pydantic import BaseModel,Field
from sqlalchemy.exc import IntegrityError
from db import Conversation, SessionLocal,Message,User
from rag import retrieve
from sqlalchemy.orm import Session
from sqlalchemy import func
from passlib.context import CryptContext
from datetime import datetime,timedelta,timezone
from jose import JWTError,jwt
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
import os
from openai import OpenAI

DEEPSEEK_API_KEY = os.environ.get("DEEPSEEK_API_KEY")
deepseek = OpenAI(
    api_key=DEEPSEEK_API_KEY or "placeholder",
    base_url="https://api.deepseek.com",
)

SECRET_KEY = "dev-secret-9f3a7c-change-me-in-production"
ALGORITHM = "HS256"
ACCESS_TOKEN_EXPIRE_MINUTES =60

security = HTTPBearer()


app = FastAPI(title="第一个 FastAPI 应用")

from fastapi.responses import HTMLResponse

@app.get("/", include_in_schema=False)
def index():
    return HTMLResponse(
        "<h1>AI Assistant API</h1>"
        "<p><a href='/docs'>接口文档 /docs</a></p>"
        "<hr>"
        "<p style='color:#888;font-size:12px'>"
        "<a href='https://beian.miit.gov.cn/' target='_blank'>琼ICP备2026018100号-1</a>"
        "</p>"
    )

@app.exception_handler(IntegrityError)
def handle_integrity_error(request: Request, exc: IntegrityError):
    return JSONResponse(
        status_code=409,
        content={"detail": "数据冲突：违反唯一约束或外键约束"},
    )

def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()

pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")

def password_hash(plain:str):
    return pwd_context.hash(plain)

def verify_password(plain:str, hashed:str):
    return pwd_context.verify(plain, hashed)

def get_current_user_jwt(
    creds: HTTPAuthorizationCredentials = Depends(security),
    db: Session = Depends(get_db),
):
    token = creds.credentials
    try:
        payload = jwt.decode(token, SECRET_KEY, algorithms=[ALGORITHM])
        username = payload.get("sub")
    except JWTError:
        raise HTTPException(status_code=401, detail="无效或过期的token")

    user = db.query(User).filter(User.username == username).first()
    if not user:
        raise HTTPException(status_code=401, detail="用户不存在")
    return user

def build_history(conv: Conversation, db: Session) -> list[dict]:
    """把这条对话的全部消息拼成 OpenAI 格式，system 用对话的 persona。"""
    system_prompt = conv.persona or "你是一个简洁、直接的中文助手，回答不超过三句话。"
    messages = [{"role": "system", "content": system_prompt}]

    rows = (
        db.query(Message)
        .filter(Message.conversation_id == conv.id)
        .order_by(Message.id.asc())
        .all()
    )
    for m in rows:
        if m.role in ("user", "assistant"):
            messages.append({"role": m.role, "content": m.content})
    return messages

class UserCreate(BaseModel):
    username: str = Field(min_length=3, max_length=50, description="用户名")
    password: str = Field(min_length=6, max_length=72, description="密码,至少6个字符")

@app.post("/register",summary="注册用户")
def register(data:UserCreate,db:Session =Depends(get_db)):
    exists = db.query(User).filter(User.username == data.username).first()
    if exists:
        raise HTTPException(status_code=400, detail="用户名已存在")

    user = User(username=data.username, password=password_hash(data.password))
    db.add(user)
    db.commit()
    db.refresh(user)
    return {"id": user.id, "username": user.username}

class UserLogin(BaseModel):
    username: str
    password: str

def creat_access_token(username:str) -> str:
    expire = datetime.now(timezone.utc) + timedelta(minutes=ACCESS_TOKEN_EXPIRE_MINUTES)
    payload = {
        "sub": username,
        "exp": expire
    }
    return jwt.encode(payload, SECRET_KEY, algorithm=ALGORITHM)

@app.post("/login", summary="登录,返回token")
def login (data:UserLogin, db:Session =Depends(get_db)):
    user = db.query(User).filter(User.username == data.username).first()

    if not user or not verify_password(data.password, user.password):
        raise HTTPException(status_code=401, detail="用户名或密码错误")

    token = creat_access_token(user.username)
    return {"access_token": token,"token_type":"bearer"}

@app.get("/users/me", summary="当前登录用户(JWT)")
def read_users_me(user: User = Depends(get_current_user_jwt)):
    return {"id": user.id, "username": user.username}

class ChatIn(BaseModel):
    content: str = Field(min_length=1, max_length=2000, description="用户说的话")


@app.post("/conversations/{conv_id}/messages", summary="发一条消息并拿到 AI 回复")
def add_message(
        conv_id: int,
        data: ChatIn,
        db: Session = Depends(get_db),
        user: User = Depends(get_current_user_jwt),
):
    conv = must_get_own_conversation(conv_id, db, user)

    # 1. 先把用户这句话落库：后面模型挂了，用户的话也不会丢
    user_msg = Message(conversation_id=conv_id, role="user", content=data.content)
    db.add(user_msg)
    db.commit()
    db.refresh(user_msg)

    # 2. 带上全部历史调模型
    if not DEEPSEEK_API_KEY:
        raise HTTPException(status_code=503, detail="服务端未配置 DEEPSEEK_API_KEY")
    try:
        resp = deepseek.chat.completions.create(
            model="deepseek-chat",
            messages=build_history(conv, db),
            temperature=0.7,
        )
        answer = resp.choices[0].message.content
    except Exception as exc:
        raise HTTPException(status_code=502, detail=f"模型调用失败：{exc}") from exc

    # 3. 回复也落库，下次请求才带得上
    ai_msg = Message(conversation_id=conv_id, role="assistant", content=answer)
    db.add(ai_msg)
    db.commit()
    db.refresh(ai_msg)

    return {
        "user": {"id": user_msg.id, "role": user_msg.role, "content": user_msg.content},
        "assistant": {"id": ai_msg.id, "role": ai_msg.role, "content": ai_msg.content},
    }

@app.post("/conversations/{conv_id}/ask", summary="RAG 问答：先查资料再回答")
def ask_with_rag(
        conv_id: int,
        data: ChatIn,
        db: Session = Depends(get_db),
        user: User = Depends(get_current_user_jwt),
):
    conv = must_get_own_conversation(conv_id, db, user)

    # 1. 先存用户的话
    user_msg = Message(conversation_id=conv_id, role="user", content=data.content)
    db.add(user_msg)
    db.commit()
    db.refresh(user_msg)

    # 2. 检索相关资料
    try:
        docs = retrieve(data.content)
    except Exception as exc:
        raise HTTPException(status_code=502, detail=f"检索失败：{exc}") from exc

    # 3. 把资料拼进 system prompt
    history = build_history(conv, db)
    persona = history[0]["content"]
    context = "\n\n".join(docs)
    history[0] = {
        "role": "system",
        "content": (
            f"{persona}\n\n"
            "你只能根据下面的资料回答问题。资料里没有的内容，"
            '就说"资料里没有提到"，不要编造。\n\n'
            f"资料：\n{context}"
        ),
    }

    # 4. 调模型
    if not DEEPSEEK_API_KEY:
        raise HTTPException(status_code=503, detail="服务端未配置 DEEPSEEK_API_KEY")
    try:
        resp = deepseek.chat.completions.create(
            model="deepseek-chat",
            messages=history,
            temperature=0.1,
        )
        answer = resp.choices[0].message.content
    except Exception as exc:
        raise HTTPException(status_code=502, detail=f"模型调用失败：{exc}") from exc

    # 5. 回答入库
    ai_msg = Message(conversation_id=conv_id, role="assistant", content=answer)
    db.add(ai_msg)
    db.commit()
    db.refresh(ai_msg)

    return {
        "user": {"id": user_msg.id, "role": user_msg.role, "content": user_msg.content},
        "assistant": {"id": ai_msg.id, "role": ai_msg.role, "content": ai_msg.content},
        "sources": docs,
    }



@app.get("/conversations/{conv_id}/messages", summary="取某个对话的消息")
def list_messages(
        conv_id: int,
        db: Session = Depends(get_db),
        user: User = Depends(get_current_user_jwt),
):
    must_get_own_conversation(conv_id, db, user)

    rows = (
        db.query(Message)
        .filter(Message.conversation_id == conv_id)
        .order_by(Message.id.asc())
        .all()
    )
    return [{"id": r.id, "role": r.role, "content": r.content} for r in rows]

@app.get("/conversations", summary="对话列表(带消息数)")
def list_conversations(
    skip: int = Query(default=0, ge=0),
    limit: int = Query(default=20, ge=1, le=100),
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user_jwt),
):
    rows = (
        db.query(
            Conversation.id,
            Conversation.title,
            Conversation.persona,
            Conversation.created_at,
            func.count(Message.id).label("message_count"),
        )
        .outerjoin(Message, Message.conversation_id == Conversation.id)
        .filter(Conversation.user_id == user.id)
        .group_by(
            Conversation.id,
            Conversation.title,
            Conversation.persona,
            Conversation.created_at,
        )
        .order_by(Conversation.id.desc())
        .offset(skip)
        .limit(limit)
        .all()
    )
    return [
        {
            "id": r.id,
            "title": r.title,
            "persona": r.persona,
            "created_at": r.created_at.strftime("%Y-%m-%d %H:%M"),
            "message_count": r.message_count,
        }
        for r in rows
    ]

def must_get_own_conversation(conv_id: int, db: Session, user: User) -> Conversation:
    """查当前用户名下的对话，查不到就 404（不区分"不存在"和"不是你的"）"""
    conv = (
        db.query(Conversation)
        .filter(Conversation.id == conv_id, Conversation.user_id == user.id)
        .first()
    )
    if not conv:
        raise HTTPException(status_code=404, detail=f"对话 {conv_id} 不存在")
    return conv

class ConversationCreate(BaseModel):
    title: str = Field(default="新对话", max_length=50, description="对话标题")
    persona: str = Field(default="", max_length=200, description="人设描述")

@app.middleware("http")
async def add_process_time(request: Request, call_next):
    start = time.perf_counter()
    response = await call_next(request)
    cost = (time.perf_counter() - start) * 1000
    response.headers["X-Process-Time"] = f"{cost:.1f}ms"
    return response

@app.post("/conversations", summary="新建一个对话")
def create_conversation(
    data: ConversationCreate,
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user_jwt),
):
    conv = Conversation(user_id=user.id,title=data.title, persona=data.persona)
    db.add(conv)
    db.commit()
    db.refresh(conv)
    return {
        "id": conv.id,
        "title": conv.title,
        "persona": conv.persona,
        "created_at": conv.created_at.strftime("%Y-%m-%d %H:%M"),
    }

@app.get("/conversations/{conv_id}", summary="按 id 查对话")
def get_conversation(
    conv_id: int,
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user_jwt),
):

    conv = must_get_own_conversation(conv_id, db, user)

    if not conv:
        raise HTTPException(status_code=404, detail=f"对话 {conv_id} 不存在")

    return {
        "id": conv.id,
        "title": conv.title,
        "persona": conv.persona,
        "created_at": conv.created_at.strftime("%Y-%m-%d %H:%M"),
    }
@app.get("/")
def read_root():
    return {"message": "hello"}


@app.get("/users/{user_id}")
def read_user(user_id: int, verbose: bool = False):
    return {
        "user_id": user_id,
        "verbose": verbose,
        "user_id 的类型": str(type(user_id)),
    }

@app.get("/user/hello")
def user_hello():
    return {"msg": "我正在学习 FastAPI ......"}

@app.get("/news/{news_id}")
async def get_news(news_id: int = Path(...,gt=0,le=100,description="新闻ID范围1~100")):
    return {"news_id": news_id, "title": f"新闻ID为{news_id}"}

@app.get("/news1/{news_name}")
async def get_item(news_name: str = Path(..., min_length=2, max_length=10, description="新闻名称范围2~10")):
    return {"news_name": f"新闻名称为{news_name}"}

@app.get("/book/query")
async def query_book(
    category: str = Query(
        default="Python开发",
        min_length=5,
        max_length=255,
        description="图书分类",
    ),
    price: float = Query(
        ...,
        ge=50,
        le=100,
        description="价格",
    ),
):
    return {"category": category, "price": price}

class Book(BaseModel):
    id: int | None = None
    name:str = Field(min_length=2, max_length=20)
    author:str = Field(min_length=2, max_length=10)
    publisher:str = Field(default="咕咕嘎嘎出版社")
    price:float = Field(gt=0, description="价格")

@app.post("/book")
async def create_book(book: Book):
    return {"id": book.id,
            "author": book.author,
            "publisher": book.publisher,
            "price": book.price}

