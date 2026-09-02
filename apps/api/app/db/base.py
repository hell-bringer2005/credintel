from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column
from sqlalchemy import DateTime, func
import datetime

class Base(DeclarativeBase):
    """Base model class for all SQLAlchemy ORM entities."""
    pass
