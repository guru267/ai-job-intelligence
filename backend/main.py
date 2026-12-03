from fastapi import FastAPI
from sqlalchemy import text

from app.database import engine, Base
from app.models import (
    User,
    Resume,
    JobDescription,
    JobApplication,
    AIAnalysis
)
from app.routes.resume import router as resume_router
from app.routes.ai import router as ai_router
from app.routes.auth import router as auth_router
from app.routes.job import router as job_router
from app.routes.application import router as application_router


app = FastAPI(
    title="AI Job Intelligence Platform"
)

# Create database tables
Base.metadata.create_all(bind=engine)


@app.get("/")
def home():
    return {
        "message": "AI Job Intelligence Platform API is running"
    }


@app.get("/health")
def health_check():
    try:
        with engine.connect() as connection:
            connection.execute(text("SELECT 1"))

        return {
            "status": "healthy",
            "database": "connected"
        }

    except Exception as e:
        return {
            "status": "unhealthy",
            "database": "disconnected",
            "error": str(e)
        }


# Resume routes
app.include_router(auth_router)
app.include_router(resume_router)
app.include_router(ai_router)
app.include_router(job_router)  
app.include_router(application_router)