from fastapi import FastAPI
from app.db.session import create_tables
from app.api.routes import tasks

app = FastAPI(title="Task API", version="0.1.0")
create_tables()
app.include_router(tasks.router)

@app.get("/health")
def health():
    return {"status": "ok"}
