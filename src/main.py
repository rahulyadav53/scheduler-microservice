import datetime
from fastapi import FastAPI, HTTPException
from contextlib import asynccontextmanager

from src.routers import jobs
from src.dependencies.dependencies import (
    get_job_scheduler, 
    cleanup_dependencies, 
    check_database_health,
    get_logger
)


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Application lifespan management"""
    logger = get_logger()    
    try:
        logger.info("Starting Job Scheduler Microservice...") 

        # Initialize the job scheduler (this also initializes database)
        await get_job_scheduler()
        logger.info("Job Scheduler Microservice started successfully")
        
        yield
        
    except Exception as e:
        logger.error(f"Failed to start application: {e}")
        raise
    finally:
        logger.info("Shutting down Job Scheduler Microservice...")
        await cleanup_dependencies()
        logger.info("Job Scheduler Microservice shut down complete")


app = FastAPI(
    title="Job Scheduler Microservice",
    description="A microservice for scheduling and managing jobs with CRON and interval support",
    version="1.0.0",
    lifespan=lifespan,
    docs_url="/docs",
    redoc_url="/redoc",
    openapi_url="/openapi.json"
)


# Include routers
app.include_router(
    jobs.router, 
    prefix="/api/v1/jobs", 
    tags=["jobs"]
)


@app.get("/", tags=["root"])
async def read_root():
    return {
        "message": "Welcome to the Job Scheduler Microservice!",
        "version": "1.0.0",
        "docs": "/docs",
        "health": "/health"
    }


@app.get("/health", tags=["health"])
async def health_check():
    """Comprehensive health check endpoint"""
    try:
        db_health = await check_database_health()
        
        overall_status = "healthy" if (
            db_health["status"] == "healthy" 
        ) else "unhealthy"
        
        return {
            "status": overall_status,
            "timestamp": datetime.timestamp.utcnow().isoformat() + "Z", 
            "services": {
                "database": db_health
            }
        }
        
    except Exception as e:
        raise HTTPException(
            status_code=503,
            detail=f"Health check failed: {str(e)}"
        )


@app.get("/info", tags=["info"])
async def app_info():
    """Application information endpoint"""
    return {
        "name": "Job Scheduler Microservice",
        "version": "1.0.0",
        "description": "A microservice for scheduling and managing jobs",
        "endpoints": {
            "jobs": "/jobs",
            "health": "/health",
            "docs": "/docs"
        },
        "supported_schedule_types": ["cron", "interval"],
        "examples": {
            "cron": "0 9 * * 1 (every Monday at 9 AM)",
            "interval": "30s, 5m, 1h, 2d"
        }
    }


# Global exception handler
@app.exception_handler(500)
async def internal_server_error_handler(request, exc):
    """Handle internal server errors"""
    logger = get_logger()
    logger.error(f"Internal server error: {exc}")
    
    return {
        "error": "Internal Server Error",
        "message": "An unexpected error occurred",
        "status_code": 500
    }

@app.exception_handler(400)
async def bad_request_handler(request, exc):
    """Handle 400 errors"""
    return {
        "error": "Bad Request",
        "message": f"The request body could be wrong or was missing required parameters",
        "status_code": 400
    }

@app.exception_handler(404)
async def not_found_handler(request, exc):
    """Handle 404 errors"""
    return {
        "error": "Not Found",
        "message": f"The requested resource was not found",
        "status_code": 404
    }

if __name__ == "__main__":
    import uvicorn
    
    uvicorn.run(
        "src.main:app",
        host="0.0.0.0",
        port=8000,
        reload=True,
        log_level="info"
    )