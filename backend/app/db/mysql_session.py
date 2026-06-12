from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

from app.core.config import settings

mysql_engine = create_engine(
    settings.mysql_url,
    pool_pre_ping=True,
    pool_recycle=3600,
)
MySQLSessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=mysql_engine)
