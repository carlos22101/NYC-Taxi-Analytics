"""
api/main.py
FastAPI — expone OLAP queries y predicciones ML.
Uso: uvicorn api.main:app --reload
"""

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from api.routers import olap, predict

app = FastAPI(
    title="NYC Taxi Analytics API",
    description="OLAP queries sobre el warehouse + inferencia ML en vivo",
    version="1.0.0"
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173", "http://localhost:3000"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(olap.router,    prefix="/olap",    tags=["OLAP"])
app.include_router(predict.router, prefix="/predict", tags=["ML"])

@app.get("/")
def root():
    return {"status": "ok", "message": "NYC Taxi Analytics API"}

@app.get("/health")
def health():
    return {"status": "healthy"}
