
from typing import cast

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel
from sqlalchemy.orm import Session

from app.database import SessionLocal
from app.models.job import JobDescription
from app.models.resume import Resume
from app.models.analysis import AIAnalysis
from app.utils.security import get_current_user_id
from app.services.job_ai_service import analyze_job_description
from app.services.matching_service import match_resume_with_job
from app.services.analysis_service import save_ai_analysis


router = APIRouter(
    prefix="/job",
    tags=["Job Description"]
)


# =========================================================
# DATABASE DEPENDENCY
# =========================================================

def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


# =========================================================
# REQUEST MODEL
# =========================================================

class JobDescriptionRequest(BaseModel):
    title: str
    company: str | None = None
    description: str


# =========================================================
# GET USER'S JOB DESCRIPTIONS
# =========================================================

@router.get("/list")
def get_jobs(
    user_id: int = Depends(get_current_user_id),
    db: Session = Depends(get_db)
):
    jobs = (
        db.query(JobDescription)
        .filter(JobDescription.user_id == user_id)
        .order_by(JobDescription.id.desc())
        .all()
    )

    return {
        "count": len(jobs),
        "jobs": [
            {
                "job_id": cast(int, job.id),
                "title": job.title,
                "company": job.company,
                "description": job.description
            }
            for job in jobs
        ]
    }


# =========================================================
# CREATE JOB DESCRIPTION AND ANALYZE WITH AI
# =========================================================

@router.post("/create")
def create_job_description(
    request: JobDescriptionRequest,
    user_id: int = Depends(get_current_user_id),
    db: Session = Depends(get_db)
):
    try:
        # 1. Save the job description first
        job = JobDescription(
            user_id=user_id,
            title=request.title,
            company=request.company,
            description=request.description
        )

        db.add(job)
        db.commit()
        db.refresh(job)

        # 2. Run AI analysis
        ai_analysis = None
        ai_error = None
        analysis_id = None

        try:
            ai_analysis = analyze_job_description(
                request.description
            )

            # 3. Save AI analysis
            analysis = save_ai_analysis(
                db=db,
                user_id=user_id,
                analysis_type="job_description_analysis",
                result=ai_analysis,
                job_id=cast(int, job.id)
            )

            analysis_id = cast(int, analysis.id)

        except Exception as e:
            # The job remains saved if AI is unavailable
            ai_error = str(e)

        # 4. Build response
        response = {
            "message": "Job description saved successfully",
            "job_id": cast(int, job.id),
            "title": job.title,
            "company": job.company,
            "analysis_id": analysis_id,
            "ai_analysis": ai_analysis
        }

        if ai_error:
            response["ai_status"] = "unavailable"
            response["ai_error"] = ai_error
        else:
            response["ai_status"] = "completed"

        return response

    except Exception as e:
        db.rollback()
        raise HTTPException(
            status_code=500,
            detail=f"Failed to save job description: {str(e)}"
        )


# =========================================================
# MATCH RESUME WITH JOB
# =========================================================

@router.post("/{job_id}/match/{resume_id}")
def match_resume_to_job(
    job_id: int,
    resume_id: int,
    user_id: int = Depends(get_current_user_id),
    db: Session = Depends(get_db)
):
    try:
        # 1. Find job belonging to logged-in user
        job = (
            db.query(JobDescription)
            .filter(
                JobDescription.id == job_id,
                JobDescription.user_id == user_id
            )
            .first()
        )

        if not job:
            raise HTTPException(
                status_code=404,
                detail="Job description not found"
            )

        # 2. Find resume belonging to logged-in user
        resume = (
            db.query(Resume)
            .filter(
                Resume.id == resume_id,
                Resume.user_id == user_id
            )
            .first()
        )

        if not resume:
            raise HTTPException(
                status_code=404,
                detail="Resume not found"
            )

        # 3. Match resume with job
        result = match_resume_with_job(
            str(resume.extracted_text),
            str(job.description)
        )

        # 4. Save matching result
        analysis = save_ai_analysis(
            db=db,
            user_id=user_id,
            analysis_type="resume_job_match",
            result=result,
            resume_id=cast(int, resume.id),
            job_id=cast(int, job.id)
        )

        # 5. Return result
        return {
            "message": "Resume matched with job successfully",
            "analysis_id": cast(int, analysis.id),
            "job_id": cast(int, job.id),
            "resume_id": cast(int, resume.id),
            "match_analysis": result
        }

    except HTTPException:
        raise

    except Exception as e:
        db.rollback()
        raise HTTPException(
            status_code=500,
            detail=f"Failed to match resume with job: {str(e)}"
        )


# =========================================================
# GET SAVED AI ANALYSIS
# =========================================================

@router.get("/analysis/{analysis_id}")
def get_analysis(
    analysis_id: int,
    user_id: int = Depends(get_current_user_id),
    db: Session = Depends(get_db)
):
    analysis = (
        db.query(AIAnalysis)
        .filter(
            AIAnalysis.id == analysis_id,
            AIAnalysis.user_id == user_id
        )
        .first()
    )

    if not analysis:
        raise HTTPException(
            status_code=404,
            detail="AI analysis not found"
        )

    return {
        "id": cast(int, analysis.id),
        "analysis_type": analysis.analysis_type,
        "resume_id": analysis.resume_id,
        "job_id": analysis.job_id,
        "result": analysis.result
    }


# =========================================================
# GET MATCH HISTORY
# IMPORTANT: Keep this BEFORE /{job_id}
# =========================================================

@router.get("/match-history")
def get_match_history(
    user_id: int = Depends(get_current_user_id),
    db: Session = Depends(get_db)
):
    analyses = (
        db.query(AIAnalysis)
        .filter(
            AIAnalysis.user_id == user_id,
            AIAnalysis.analysis_type == "resume_job_match"
        )
        .order_by(AIAnalysis.id.desc())
        .all()
    )

    return {
        "count": len(analyses),
        "matches": [
            {
                "analysis_id": cast(int, analysis.id),
                "resume_id": analysis.resume_id,
                "job_id": analysis.job_id,
                "result": analysis.result
            }
            for analysis in analyses
        ]
    }


# =========================================================
# GET SINGLE JOB DESCRIPTION
# Keep this AFTER /match-history
# =========================================================

@router.get("/{job_id}")
def get_job(
    job_id: int,
    user_id: int = Depends(get_current_user_id),
    db: Session = Depends(get_db)
):
    job = (
        db.query(JobDescription)
        .filter(
            JobDescription.id == job_id,
            JobDescription.user_id == user_id
        )
        .first()
    )

    if not job:
        raise HTTPException(
            status_code=404,
            detail="Job description not found"
        )

    return {
        "job_id": cast(int, job.id),
        "title": job.title,
        "company": job.company,
        "description": job.description
    }


# =========================================================
# DELETE JOB DESCRIPTION
# =========================================================

@router.delete("/{job_id}")
def delete_job(
    job_id: int,
    user_id: int = Depends(get_current_user_id),
    db: Session = Depends(get_db)
):
    job = (
        db.query(JobDescription)
        .filter(
            JobDescription.id == job_id,
            JobDescription.user_id == user_id
        )
        .first()
    )

    if not job:
        raise HTTPException(
            status_code=404,
            detail="Job description not found"
        )

    db.delete(job)
    db.commit()

    return {
        "message": "Job description deleted successfully",
        "job_id": job_id
    }
