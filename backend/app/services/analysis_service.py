import json

from sqlalchemy.orm import Session

from app.models.analysis import AIAnalysis


def save_ai_analysis(
    db: Session,
    user_id: int,
    analysis_type: str,
    result: dict,
    resume_id: int | None = None,
    job_id: int | None = None
):
    analysis = AIAnalysis(
        user_id=user_id,
        resume_id=resume_id,
        job_id=job_id,
        analysis_type=analysis_type,
        result=json.dumps(result)
    )

    db.add(analysis)
    db.commit()
    db.refresh(analysis)

    return analysis