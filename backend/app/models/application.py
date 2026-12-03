from sqlalchemy import Column, Integer, String, ForeignKey

from app.database import Base



class JobApplication(Base):
    __tablename__ = "job_applications"

    id = Column(
        Integer,
        primary_key=True,
        index=True
    )

    user_id = Column(
        Integer,
        ForeignKey("users.id"),
        nullable=False
    )

    company = Column(
        String,
        nullable=False
    )

    job_title = Column(
        String,
        nullable=False
    )

    status = Column(
        String,
        default="Applied"
    )