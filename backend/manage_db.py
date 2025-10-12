#!/usr/bin/env python3
"""
Database management CLI script for the Audit Readiness Chatbot
"""
import argparse
import logging
import sys
from pathlib import Path

# Add the app directory to the path
sys.path.append(str(Path(__file__).parent))

from app.db.init_db import init_database, reset_database, check_database_connection
from app.db.database import DatabaseManager

# Setup logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)


def main():
    parser = argparse.ArgumentParser(description="Database management for Audit Readiness Chatbot")
    parser.add_argument(
        "command",
        choices=["init", "reset", "check", "info"],
        help="Database command to execute"
    )
    
    args = parser.parse_args()
    
    try:
        if args.command == "init":
            logger.info("Initializing database...")
            init_database()
            logger.info("Database initialization completed successfully")
            
        elif args.command == "reset":
            confirm = input("This will delete all data. Are you sure? (yes/no): ")
            if confirm.lower() == "yes":
                logger.info("Resetting database...")
                reset_database()
                logger.info("Database reset completed successfully")
            else:
                logger.info("Database reset cancelled")
                
        elif args.command == "check":
            logger.info("Checking database connection...")
            if check_database_connection():
                logger.info("✅ Database connection successful")
            else:
                logger.error("❌ Database connection failed")
                sys.exit(1)
                
        elif args.command == "info":
            logger.info("Database connection information:")
            info = DatabaseManager.get_connection_info()
            for key, value in info.items():
                logger.info(f"  {key}: {value}")
                
    except Exception as e:
        logger.error(f"Command failed: {e}")
        sys.exit(1)


if __name__ == "__main__":
    main()