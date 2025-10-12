"""
Database initialization and setup utilities
"""
from sqlalchemy.orm import Session
from app.db.database import engine, Base, SessionLocal
from app.core.config import settings
from app.models import *  # Import all models to register them
import logging

logger = logging.getLogger(__name__)


def create_tables():
    """Create all database tables"""
    try:
        Base.metadata.create_all(bind=engine)
        logger.info("Database tables created successfully")
    except Exception as e:
        logger.error(f"Error creating database tables: {e}")
        raise


def init_database():
    """Initialize the database with tables and initial data"""
    logger.info("Initializing database...")
    
    # Create tables
    create_tables()
    
    # Add any initial data here if needed
    db = SessionLocal()
    try:
        # Example: Create default compliance frameworks
        # This would be expanded in later tasks
        logger.info("Database initialization completed")
    except Exception as e:
        logger.error(f"Error during database initialization: {e}")
        db.rollback()
        raise
    finally:
        db.close()


def reset_database():
    """Drop all tables and recreate them (use with caution!)"""
    logger.warning("Resetting database - all data will be lost!")
    
    try:
        Base.metadata.drop_all(bind=engine)
        logger.info("All tables dropped")
        
        Base.metadata.create_all(bind=engine)
        logger.info("All tables recreated")
        
    except Exception as e:
        logger.error(f"Error resetting database: {e}")
        raise


def check_database_connection():
    """Check if database connection is working"""
    try:
        from sqlalchemy import text
        db = SessionLocal()
        # Try a simple query
        db.execute(text("SELECT 1"))
        db.close()
        logger.info("Database connection successful")
        return True
    except Exception as e:
        logger.error(f"Database connection failed: {e}")
        return False


if __name__ == "__main__":
    # Setup logging
    logging.basicConfig(level=logging.INFO)
    
    # Initialize database
    init_database()