"""
Database initialization script
"""
import logging
from app.core.database import init_db, engine
from app.core.sample_data import load_sample_data

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


def main():
    """Initialize database and load sample data"""
    logger.info("Creating database tables...")
    init_db()
    logger.info("Database tables created successfully")
    
    logger.info("Loading sample data...")
    load_sample_data()
    logger.info("Sample data loaded successfully")
    
    logger.info("Database initialization complete!")


if __name__ == "__main__":
    main()
