
from fastapi import FastAPI

from database import Base, engine
import models

from routers import auth, tasks, agent

Base.metadata.create_all(bind=engine)

app = FastAPI(
    title="TODO List API",
    description="Backend API for the TODO List application",
    version="1.0.0"
)

app.include_router(auth.router)
app.include_router(tasks.router)
app.include_router(agent.router)



@app.get("/")
def root():
    return {"message": "TODO List API is running", "status": "ok"}


@app.get("/health")
def health():
    return {"status": "ok"}
