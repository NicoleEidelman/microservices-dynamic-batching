from sqlalchemy import String, Text
from sqlalchemy.orm import Mapped, mapped_column
from common.db import Base

class Job(Base):
    __tablename__ = "jobs"
    
    id: Mapped[str] = mapped_column(String(64), primary_key=True)
    payload: Mapped[str] = mapped_column(Text, nullable=False)
    status: Mapped[str] = mapped_column(String(32), nullable=False, server_default="queued")
    result: Mapped[str | None] = mapped_column(Text, nullable=True)