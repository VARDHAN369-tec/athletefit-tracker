from datetime import date
from sqlalchemy import Boolean, Date, Float, ForeignKey, Integer, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column, relationship
from ..database import Base

class DailyCheckin(Base):
    __tablename__ = "daily_checkins"
    __table_args__ = (UniqueConstraint("athlete_id", "date", name="uq_checkin_day"),)

    id: Mapped[int] = mapped_column(primary_key=True)
    athlete_id: Mapped[int] = mapped_column(ForeignKey("athletes.id", ondelete="CASCADE"))
    date: Mapped[date] = mapped_column(Date, default=date.today)

    mood: Mapped[int] = mapped_column(Integer)
    sleep_hours: Mapped[float] = mapped_column(Float)
    sleep_quality: Mapped[int] = mapped_column(Integer)
    recovery: Mapped[int] = mapped_column(Integer)
    energy: Mapped[int] = mapped_column(Integer)
    motivation: Mapped[int] = mapped_column(Integer, default=5)
    stress: Mapped[int] = mapped_column(Integer)
    soreness: Mapped[int] = mapped_column(Integer)
    fatigue: Mapped[int] = mapped_column(Integer, default=0)
    pain: Mapped[int] = mapped_column(Integer, default=0)
    injury: Mapped[bool] = mapped_column(Boolean, default=False)
    rest_requirement: Mapped[int] = mapped_column(Integer, default=0)

    readiness_score: Mapped[int | None] = mapped_column(Integer, nullable=True)
    recovery_score: Mapped[int | None] = mapped_column(Integer, nullable=True)

    athlete: Mapped["Athlete"] = relationship("Athlete", back_populates="checkins")
