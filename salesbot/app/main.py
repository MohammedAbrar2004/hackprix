from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.database import engine
from app.models import SalesRecord, Base
from app.routes import upload, analytics, forecast, strategy, chat

app = FastAPI(title="SalesBot", version="1.0.0")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173", "http://localhost:3000", "http://localhost:8080"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Only create the sales_records table — shared tables (chat_sessions, chat_messages)
# are owned by FinBot and already exist in the DB.
Base.metadata.create_all(bind=engine, tables=[SalesRecord.__table__])

app.include_router(upload.router)
app.include_router(analytics.router)
app.include_router(forecast.router)
app.include_router(strategy.router)
app.include_router(chat.router)


@app.get("/")
def root():
    return {"message": "SalesBot running", "port": 8002}


@app.get("/health")
def health():
    return {"status": "ok"}
