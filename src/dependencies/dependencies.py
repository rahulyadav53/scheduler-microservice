import logging
import os
from functools import lru_cache
from typing import Optional

from pydantic import Field
from fastapi import HTTPException, status
from pydantic_settings import BaseSettings


from src.repositories.PostgreSQLConnection import PostgreSQLConnection
from src.repositories.IDbConnection import IDbConnection
from src.services.jobScheduler import JobSchedulerService


class DatabaseSettings(BaseSettings):
    """Database configuration settings"""
    
    # Database connection settings
    database_host: str = Field(default="localhost", env="DB_HOST")
    database_port: int = Field(default=5432, env="DB_PORT")
    database_name: str = Field(default="scheduler_db", env="DB_NAME")
    database_user: str = Field(default="postgres", env="DB_USER")
    database_password: str = Field(default="password", env="DB_PASSWORD")
    
    # Connection pool settings
    min_pool_size: int = Field(default=1, env="DB_MIN_POOL_SIZE")
    max_pool_size: int = Field(default=10, env="DB_MAX_POOL_SIZE")
    command_timeout: int = Field(default=60, env="DB_COMMAND_TIMEOUT")
    
    # SSL and other connection options
    database_ssl: bool = Field(default=False, env="DB_SSL")
    
    model_config = {
        "env_file": ".env", 
        "case_sensitive": False, 
        "extra": "ignore"
    }
    
    @property
    def database_url(self) -> str:
        """Generate database URL from individual components"""
        ssl_suffix = "?sslmode=require" if self.database_ssl else ""
        return (
            f"postgresql://{self.database_user}:{self.database_password}"
            f"@{self.database_host}:{self.database_port}/{self.database_name}{ssl_suffix}"
        )


# Global instances - Singleton pattern
_database_settings: Optional[DatabaseSettings] = None
_db_connection: Optional[IDbConnection] = None
_job_scheduler: Optional[JobSchedulerService] = None
_logger: Optional[logging.Logger] = None


# @lru_cache()
def get_database_settings() -> DatabaseSettings:
    """Get database settings (cached)"""
    global _database_settings
    if _database_settings is None:
        _database_settings = DatabaseSettings()
    return _database_settings


def get_logger() -> logging.Logger:
    """Get configured logger"""
    global _logger
    if _logger is None:
        logging.basicConfig(
            level=logging.INFO,
            format="%(asctime)s - %(name)s - %(levelname)s - %(message)s"
        )
        _logger = logging.getLogger("scheduler_service")
    return _logger


async def get_database_connection() -> IDbConnection:
    """Get database connection dependency"""
    global _db_connection
    
    if _db_connection is None:
        try:
            settings = get_database_settings()
            logger = get_logger()
            
            logger.info("Initializing database connection...")
            _db_connection = PostgreSQLConnection(settings)
            await _db_connection.connect()
            
            logger.info("Database connection established successfully")
            
        except Exception as e:
            logger.error(f"Failed to establish database connection: {e}")
            raise HTTPException(
                status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
                detail=f"Database connection failed: {str(e)}"
            )
    
    return _db_connection


async def get_job_scheduler() -> JobSchedulerService:
    global _job_scheduler
    
    if _job_scheduler is None:
        try:
            logger = get_logger()
            db_connection = await get_database_connection()
            
            logger.info("Initializing job scheduler service...")
            _job_scheduler = JobSchedulerService(db_connection)
            await _job_scheduler.start_scheduler()
            
            logger.info("Job scheduler service started successfully")
            
        except Exception as e:
            logger.error(f"Failed to initialize job scheduler: {e}")
            raise HTTPException(
                status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
                detail=f"Job scheduler initialization failed: {str(e)}"
            )
    
    return _job_scheduler

async def check_database_health() -> dict:
    """Check database health by verifying connection"""
    import time
    from datetime import datetime
    
    logger = get_logger()
    
    try:
        # Check 1: Get database connection
        logger.debug("Performing database health check...")
        db_connection = await get_database_connection()
        
        if not db_connection:
            raise Exception("Database connection is None")
        
        # Verify connection is active
        if not db_connection.is_connected:
            raise Exception("Database connection is not active")
        
        return {
            "status": "healthy",
            "connected": True,
            "timestamp": datetime.timestamp.utcnow().isoformat() + "Z"
        }
        
    except Exception as e:
        logger.error(f"Database health check failed: {str(e)}")
        
        return {
            "status": "unhealthy",
            "connected": False,
            "error": str(e),
            "timestamp": datetime.timestamp.utcnow().isoformat() + "Z"
        }


async def cleanup_dependencies():
    """Cleanup all dependencies during application shutdown"""
    global _job_scheduler, _db_connection
    
    logger = get_logger()
    logger.info("Cleaning up application dependencies...")
    
    try:
        if _job_scheduler:
            logger.info("Stopping job scheduler...")
            await _job_scheduler.stop_scheduler()
            _job_scheduler = None
            logger.info("Job scheduler stopped")
        
        if _db_connection:
            logger.info("Closing database connection...")
            await _db_connection.disconnect()
            _db_connection = None
            logger.info("Database connection closed")
        
        logger.info("All dependencies cleaned up successfully")
        
    except Exception as e:
        logger.error(f"Error during dependency cleanup: {e}")