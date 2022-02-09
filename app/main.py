from fastapi import FastAPI

app = FastAPI(title="Task API", version="0.1.0")

@app.get("/")
def root():
    return {"message": "task api"}

@app.get("/health")
def health():
    return {"status": "ok"}
