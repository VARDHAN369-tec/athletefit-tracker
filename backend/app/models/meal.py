from datetime import date, datetime
from sqlalchemy import Date, DateTime, Float, ForeignKey, Integer, String, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship
from ..database import Base

class MealTemplate(Base):
    __tablename__ = "meal_templates"

    id: Mapped[int] = mapped_column(primary_key=True)
    name: Mapped[str] = mapped_column(String(120))
    meal_type: Mapped[str] = mapped_column(String(60))
    description: Mapped[str | None] = mapped_column(Text, nullable=True)
    suitable_for: Mapped[str | None] = mapped_column(String(120), nullable=True)
    training_day_type: Mapped[str | None] = mapped_column(String(60), nullable=True)

    items: Mapped[list["MealTemplateItem"]] = relationship("MealTemplateItem", back_populates="template", cascade="all, delete-orphan")

class MealTemplateItem(Base):
    __tablename__ = "meal_template_items"

    id: Mapped[int] = mapped_column(primary_key=True)
    meal_template_id: Mapped[int] = mapped_column(ForeignKey("meal_templates.id", ondelete="CASCADE"))
    food_id: Mapped[int] = mapped_column(ForeignKey("foods.id", ondelete="CASCADE"))
    quantity: Mapped[float] = mapped_column(Float, default=1.0)
    serving_multiplier: Mapped[float] = mapped_column(Float, default=1.0)

    template: Mapped[MealTemplate] = relationship("MealTemplate", back_populates="items")
    food: Mapped["Food"] = relationship("Food")

class MealLog(Base):
    __tablename__ = "meal_logs"

    id: Mapped[int] = mapped_column(primary_key=True)
    athlete_id: Mapped[int] = mapped_column(ForeignKey("athletes.id", ondelete="CASCADE"))
    date: Mapped[date] = mapped_column(Date, default=date.today)
    meal_type: Mapped[str] = mapped_column(String(60))
    notes: Mapped[str | None] = mapped_column(Text, nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)

    athlete: Mapped["Athlete"] = relationship("Athlete", back_populates="meal_logs")
    items: Mapped[list["MealLogItem"]] = relationship("MealLogItem", back_populates="meal_log", cascade="all, delete-orphan")

class MealLogItem(Base):
    __tablename__ = "meal_log_items"

    id: Mapped[int] = mapped_column(primary_key=True)
    meal_log_id: Mapped[int] = mapped_column(ForeignKey("meal_logs.id", ondelete="CASCADE"))
    food_id: Mapped[int] = mapped_column(ForeignKey("foods.id", ondelete="RESTRICT"))
    quantity: Mapped[float] = mapped_column(Float, default=1.0)
    serving_multiplier: Mapped[float] = mapped_column(Float, default=1.0)

    meal_log: Mapped[MealLog] = relationship("MealLog", back_populates="items")
    food: Mapped["Food"] = relationship("Food")
