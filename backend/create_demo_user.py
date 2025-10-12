#!/usr/bin/env python3
"""
Script to create a demo user for testing purposes
"""
import sys
import os

# Add the backend directory to the Python path
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from sqlalchemy.orm import Session
from app.db.database import SessionLocal
from app.models.user import User
# Simple password hashing for demo purposes
import hashlib

def get_password_hash(password: str) -> str:
    return hashlib.sha256(password.encode()).hexdigest()
import logging

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


def create_demo_user():
    """Create a demo user for testing"""
    db = SessionLocal()
    try:
        # Check if demo user already exists
        existing_user = db.query(User).filter(User.id == "demo-user").first()
        if existing_user:
            logger.info("Demo user already exists")
            return existing_user
        
        # Create demo user
        demo_user = User(
            id="demo-user",
            email="demo@example.com",
            full_name="Demo User",
            hashed_password=get_password_hash("demo123"),  # Simple password for demo
            role="admin",
            is_active=True
        )
        
        db.add(demo_user)
        db.commit()
        db.refresh(demo_user)
        
        logger.info(f"Demo user created successfully: {demo_user.id}")
        return demo_user
        
    except Exception as e:
        logger.error(f"Error creating demo user: {e}")
        db.rollback()
        raise
    finally:
        db.close()


if __name__ == "__main__":
    create_demo_user()