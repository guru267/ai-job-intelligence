from typing import cast
from io import BytesIO

from fastapi import APIRouter, UploadFile, File, HTTPException, Depends
from pypdf import PdfReader
from sqlalchemy.orm import Session

from app.database import SessionLocal
from app.models.resume import Resume
from app.services.ai_service import analyze_resume
from app.services.analysis_service import save_ai_analysis
from app.utils.security import get_current_user_id


router = APIRouter(
    prefix="/resume",
    tags=["Resume"]
)


def get_db():
    db = SessionLocal()

    try:
        yield db
    finally:
        db.close()


# =========================================================
# UPLOAD RESUME
# =========================================================

@router.post("/upload")
async def upload_resume(
    file: UploadFile = File(...),
    user_id: int = Depends(get_current_user_id),
    db: Session = Depends(get_db)
):
    # --------------------------------------------------
    # 1. Validate file type
    # --------------------------------------------------
    if file.content_type != "application/pdf":
        raise HTTPException(
            status_code=400,
            detail="Only PDF files are allowed"
        )

    # --------------------------------------------------
    # 2. Read uploaded file
    # --------------------------------------------------
    contents = await file.read()

    try:
        # --------------------------------------------------
        # 3. Read PDF
        # --------------------------------------------------
        pdf = PdfReader(BytesIO(contents))

        extracted_text = ""

        for page in pdf.pages:
            page_text = page.extract_text()

            if page_text:
                extracted_text += page_text + "\n"

        if not extracted_text.strip():
            raise HTTPException(
                status_code=400,
                detail="Could not extract text from the PDF"
            )

        # --------------------------------------------------
        # 4. Save resume to PostgreSQL
        # --------------------------------------------------
        resume = Resume(
            user_id=user_id,
            filename=file.filename,
            extracted_text=extracted_text
        )

        db.add(resume)
        db.commit()
        db.refresh(resume)

        # --------------------------------------------------
        # 5. Try AI analysis
        # --------------------------------------------------
        ai_analysis = None
        ai_error = None
        analysis_id = None

        try:
            ai_analysis = analyze_resume(
                extracted_text
            )

            # --------------------------------------------------
            # 6. Save AI analysis to PostgreSQL
            # --------------------------------------------------
            analysis = save_ai_analysis(
                db=db,
                user_id=user_id,
                analysis_type="resume_analysis",
                result=ai_analysis,
                resume_id=cast(int, resume.id)
            )

            analysis_id = cast(
                int,
                analysis.id
            )

        except Exception as e:
            # Gemini failure should NOT delete the resume
            ai_error = str(e)

        # --------------------------------------------------
        # 7. Build response
        # --------------------------------------------------
        response = {
            "message": "Resume uploaded successfully",
            "resume_id": cast(int, resume.id),
            "analysis_id": analysis_id,
            "filename": resume.filename,
            "pages": len(pdf.pages),
            "ai_analysis": ai_analysis
        }

        # --------------------------------------------------
        # 8. AI status
        # --------------------------------------------------
        if ai_error:
            response["ai_status"] = "unavailable"
            response["ai_error"] = ai_error
        else:
            response["ai_status"] = "completed"

        return response

    except HTTPException:
        raise

    except Exception as e:
        db.rollback()

        raise HTTPException(
            status_code=500,
            detail=f"Failed to process resume: {str(e)}"
        )


# =========================================================
# GET USER'S RESUMES
# =========================================================

@router.get("/list")
def get_resumes(
    user_id: int = Depends(get_current_user_id),
    db: Session = Depends(get_db)
):
    resumes = (
        db.query(Resume)
        .filter(
            Resume.user_id == user_id
        )
        .order_by(
            Resume.id.desc()
        )
        .all()
    )

    return {
        "count": len(resumes),
        "resumes": [
            {
                "resume_id": cast(int, resume.id),
                "filename": resume.filename,
                "text_length": len(str(resume.extracted_text))
            }
            for resume in resumes
        ]
    }
@router.get("/{resume_id}")
def get_resume(
    resume_id: int,
    user_id: int = Depends(get_current_user_id),
    db: Session = Depends(get_db)
):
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

    return {
        "resume_id": cast(int, resume.id),
        "filename": resume.filename,
        "extracted_text": resume.extracted_text
    }
@router.delete("/{resume_id}")
def delete_resume(
    resume_id: int,
    user_id: int = Depends(get_current_user_id),
    db: Session = Depends(get_db)
):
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

    db.delete(resume)
    db.commit()

    return {
        "message": "Resume deleted successfully",
        "resume_id": resume_id
    }