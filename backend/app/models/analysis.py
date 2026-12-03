from sqlalchemy import Column, Integer, Text, ForeignKey
from app.database import Base


class AIAnalysis(Base):
    __tablename__ = "ai_analyses"

    id = Column(Integer, primary_key=True, index=True)

    user_id = Column(
        Integer,
        ForeignKey("users.id"),
        nullable=False
    )

    resume_id = Column(
        Integer,
        ForeignKey("resumes.id"),
        nullable=True
    )

    job_id = Column(
        Integer,
        ForeignKey("job_descriptions.id"),
        nullable=True
    )

    analysis_type = Column(
        Text,
        nullable=False
    )

    result = Column(
        Text,
        nullable=False
    )