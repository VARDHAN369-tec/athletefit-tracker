import os
from dotenv import load_dotenv
from sqlalchemy import create_engine
from sqlalchemy.orm import DeclarativeBase, sessionmaker

load_dotenv()

DATABASE_URL = os.getenv(
    "DATABASE_URL",
    "mysql+pymysql://root:Athlete%402026@localhost:3306/athletefit"
)
if DATABASE_URL.startswith("mysql://"):
    DATABASE_URL = DATABASE_URL.replace("mysql://", "mysql+pymysql://", 1)

# Enable TLS automatically for remote managed MySQL providers (e.g., TiDB Cloud, Aiven)
is_local = "localhost" in DATABASE_URL or "127.0.0.1" in DATABASE_URL
use_ssl = (
    os.getenv("DB_SSL", "").lower() in ("1", "true", "yes")
    or (not is_local and "ssl" not in DATABASE_URL.lower())
)
connect_args = {"ssl": {}} if use_ssl else {}

engine = create_engine(
    DATABASE_URL,
    pool_pre_ping=True,
    pool_recycle=3600,
    connect_args=connect_args,
    future=True
)

SessionLocal = sessionmaker(bind=engine, autoflush=False, autocommit=False)

class Base(DeclarativeBase):
    pass

def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()
