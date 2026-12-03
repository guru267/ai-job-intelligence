from typing import cast

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel
from sqlalchemy.orm import Session

from app.database import SessionLocal
from app.models.application import JobApplication
from app.utils.security import get_current_user_id


router = APIRouter(
    prefix="/applications",
    tags=["Job Applications"]
)


def get_db():
    db = SessionLocal()

    try:
        yield db
    finally:
        db.close()


class ApplicationRequest(BaseModel):
    company: str
    job_title: str
    status: str = "Applied"


@router.post("/create")
def create_application(
    request: ApplicationRequest,
    user_id: int = Depends(get_current_user_id),
    db: Session = Depends(get_db)
):
    try:
        application = JobApplication(
            user_id=user_id,
            company=request.company,
            job_title=request.job_title,
            status=request.status
        )

        db.add(application)
        db.commit()
        db.refresh(application)

        return {
            "message": "Job application created successfully",
            "application_id": cast(int, application.id),
            "company": application.company,
            "job_title": application.job_title,
            "status": application.status
        }

    except Exception as e:
        db.rollback()

        raise HTTPException(
            status_code=500,
            detail=f"Failed to create application: {str(e)}"
        )


@router.get("/list")
def get_applications(
    user_id: int = Depends(get_current_user_id),
    db: Session = Depends(get_db)
):
    applications = (
        db.query(JobApplication)
        .filter(
            JobApplication.user_id == user_id
        )
        .order_by(
            JobApplication.id.desc()
        )
        .all()
    )

    return {
        "count": len(applications),
        "applications": [
            {
                "application_id": cast(int, application.id),
                "company": application.company,
                "job_title": application.job_title,
                "status": application.status
            }
            for application in applications
        ]
    }


@router.put("/{application_id}/status")
def update_application_status(
    application_id: int,
    status: str,
    user_id: int = Depends(get_current_user_id),
    db: Session = Depends(get_db)
):
    application = (
        db.query(JobApplication)
        .filter(
            JobApplication.id == application_id,
            JobApplication.user_id == user_id
        )
        .first()
    )

    if not application:
        raise HTTPException(
            status_code=404,
            detail="Job application not found"
        )

    setattr(application, "status", status)

    db.commit()
    db.refresh(application)

    return {
        "message": "Application status updated successfully",
        "application_id": cast(int, application.id),
        "status": application.status
    }