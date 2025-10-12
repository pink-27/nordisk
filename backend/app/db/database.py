from sqlalchemy import create_engine, event
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.orm import sessionmaker, Session
from sqlalchemy.pool import StaticPool
from app.core.config import settings
import logging

logger = logging.getLogger(__name__)

# Database engine configuration
engine_kwargs = {
    "echo": settings.debug,  # Log SQL queries in debug mode
}

# SQLite specific configuration
if "sqlite" in settings.database_url:
    engine_kwargs.update({
        "connect_args": {"check_same_thread": False},
        "poolclass": StaticPool,
    })

# Create database engine
engine = create_engine(settings.database_url, **engine_kwargs)

# Enable foreign key constraints for SQLite
if "sqlite" in settings.database_url:
    @event.listens_for(engine, "connect")
    def set_sqlite_pragma(dbapi_connection, connection_record):
        cursor = dbapi_connection.cursor()
        cursor.execute("PRAGMA foreign_keys=ON")
        cursor.close()

# Create session factory
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)

# Create base class for models
Base = declarative_base()


def get_db() -> Session:
    """Dependency to get database session"""
    db = SessionLocal()
    try:
        yield db
    except Exception as e:
        logger.error(f"Database session error: {e}")
        db.rollback()
        raise
    finally:
        db.close()


def get_db_session() -> Session:
    """Get a database session (for use outside of FastAPI dependency injection)"""
    return SessionLocal()


class DatabaseManager:
    """Database management utilities"""
    
    @staticmethod
    def health_check() -> bool:
        """Check database connectivity"""
        try:
            from sqlalchemy import text
            db = SessionLocal()
            db.execute(text("SELECT 1"))
            db.close()
            return True
        except Exception as e:
            logger.error(f"Database health check failed: {e}")
            return False
    
    @staticmethod
    def get_connection_info() -> dict:
        """Get database connection information"""
        return {
            "url": settings.database_url,
            "engine": str(engine),
            "pool_size": engine.pool.size() if hasattr(engine.pool, 'size') else "N/A",
            "checked_out": engine.pool.checkedout() if hasattr(engine.pool, 'checkedout') else "N/A",
        }