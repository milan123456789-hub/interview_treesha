from fastapi import FastAPI

from app.database import engine, Base
from app.routes import router

Base.metadata.create_all(bind=engine)

app = FastAPI(
    title="Task Management API",
    description="Simple task management with priorities, filtering, and pagination",
    version="1.0.0",
)

app.include_router(router)


@app.get("/", tags=["Health"])
def health_check():
    return {"status": "ok", "message": "Task Management API is running"}
