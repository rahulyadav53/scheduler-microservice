# Job Scheduler Microservice

A FastAPI-based microservice for scheduling and managing jobs with CRON and interval support. This service provides a RESTful API for creating, managing, and executing scheduled tasks with PostgreSQL as the database backend.

## 🚀 Features

- **CRON Job Scheduling**: Support for standard CRON expressions (e.g., `0 9 * * 1` for every Monday at 9 AM)
- **Interval Job Scheduling**: Support for interval-based scheduling (e.g., `30s`, `5m`, `1h`, `2d`)
- **RESTful API**: Complete CRUD operations for job management
- **Automatic Execution**: Jobs are automatically executed according to their schedules
- **Database Persistence**: All jobs are stored in PostgreSQL with tracking of execution history
- **Health Monitoring**: Built-in health check endpoints
- **Docker Support**: Containerized PostgreSQL setup with Docker Compose
- **API Documentation**: Auto-generated Swagger/OpenAPI documentation

## 📋 Table of Contents

- [Prerequisites](#prerequisites)
- [Installation](#installation)

- [Running the Application](#running-the-application)
- [API Endpoints](#api-endpoints)
- [Usage Examples](#usage-examples)
- [Architecture](#architecture)
- [Database Schema](#database-schema)
- [Testing](#testing)


## 🔧 Prerequisites

- Python 3.9+
- Docker and Docker Compose
- PostgreSQL (via Docker)

## 📦 Installation

1. **Clone the repository**:
   ```bash
   git clone <repository-url>
   cd scheduler-microservice
   ```

2. **Install Python dependencies**:
   ```bash
   pip install -r requirement.txt
   ```

3. **Set up environment variables**:
   ```bash
   cp .env.example .env
   # Edit .env with your configuration
   ```

4. **Start the database**:
   ```bash
   docker-compose up -d postgres
   ```

## 🏃 Running the Application

### Development Mode
```bash
# Start the FastAPI application
python src/main.py

# Or using uvicorn directly
uvicorn src.main:app --host 0.0.0.0 --port 8000 --reload
```

### Using Docker Compose (Full Stack)
```bash
# Start all services (PostgreSQL + pgAdmin)
docker-compose up -d

# Start the Python application
python src/main.py
```

The application will be available at:
- **API**: http://localhost:8000
- **Swagger Documentation**: http://localhost:8000/docs
- **ReDoc**: http://localhost:8000/redoc
- **pgAdmin** (optional): http://localhost:8080

## 🔗 API Endpoints

### Core Endpoints

| Method | Endpoint | Description |
|--------|----------|-------------|
| `GET` | `/` | Root endpoint with welcome message |
| `GET` | `/health` | Health check endpoint |
| `GET` | `/info` | Application information |
| `GET` | `/docs` | Swagger UI documentation |

### Job Management Endpoints

| Method | Endpoint | Description | Request Body |
|--------|----------|-------------|--------------|
| `GET` | `/api/v1/jobs/` | Get all jobs | None |
| `GET` | `/api/v1/jobs/{job_id}` | Get job by ID | None |
| `POST` | `/api/v1/jobs/` | Create new job | `JobCreate` |
| `PUT` | `/api/v1/jobs/{job_id}` | Update existing job  | `JobUpdate` |

## 📝 Usage Examples

### 1. Health Check
```bash
curl -X GET "http://localhost:8000/health" | jq .
```

**Response:**
```json
{
  "status": "healthy",
  "timestamp": "2024-01-15T10:30:00Z",
  "services": {
    "database": {
      "status": "healthy",
      "connected": true
    }
  }
}
```

### 2. Get All Jobs
```bash
curl -X GET "http://localhost:8000/api/v1/jobs/" \
  -H "Content-Type: application/json" | jq .
```

**Response:**
```json
[
  {
    "job_id": 1,
    "job_name": "Daily Backup",
    "job_description": "Daily database backup",
    "job_type": "backup",
    "schedule_type": "cron",
    "schedule_expression": "0 2 * * *",
    "is_active": true,
    "created_time": "2024-01-15T08:00:00Z",
    "modified_time": null,
    "last_run_timestamp": "2024-01-15T02:00:00Z",
    "next_run_timestamp": "2024-01-16T02:00:00Z"
  }
]
```

### 3. Create a CRON Job (Weekly Report - Every Monday at 9 AM)
```bash
curl -X POST "http://localhost:8000/api/v1/jobs/" \
  -H "Content-Type: application/json" \
  -d '{
    "job_name": "Weekly Sales Report",
    "job_description": "Generate weekly sales analytics report",
    "job_type": "report_generation",
    "schedule_type": "cron",
    "schedule_expression": "0 9 * * 1",
    "is_active": true
  }' | jq .
```

**Response:**
```json
{
  "job_id": 2,
  "job_name": "Weekly Sales Report",
  "job_description": "Generate weekly sales analytics report",
  "job_type": "report_generation",
  "schedule_type": "cron",
  "schedule_expression": "0 9 * * 1",
  "is_active": true,
  "created_time": "2024-01-15T10:30:00Z",
  "modified_time": null,
  "last_run_timestamp": null,
  "next_run_timestamp": "2024-01-22T09:00:00Z"
}
```

### 4. Create an Interval Job (Health Check - Every 30 seconds)
```bash
curl -X POST "http://localhost:8000/api/v1/jobs/" \
  -H "Content-Type: application/json" \
  -d '{
    "job_name": "System Health Monitor",
    "job_description": "Monitor system health and send alerts",
    "job_type": "health_check",
    "schedule_type": "interval",
    "schedule_expression": "30s",
    "is_active": true
  }' | jq .
```

### 5. Create a Data Processing Job (Every 5 minutes)
```bash
curl -X POST "http://localhost:8000/api/v1/jobs/" \
  -H "Content-Type: application/json" \
  -d '{
    "job_name": "Data Processing Pipeline",
    "job_description": "Process incoming data files from queue",
    "job_type": "data_processing",
    "schedule_type": "interval",
    "schedule_expression": "5m",
    "is_active": true
  }' | jq .
```

### 6. Get Job by ID
```bash
curl -X GET "http://localhost:8000/api/v1/jobs/1" \
  -H "Content-Type: application/json" | jq .
```

### 7. Update a Job (Disable and Change Schedule)
```bash
curl -X PUT "http://localhost:8000/api/v1/jobs/1" \
  -H "Content-Type: application/json" \
  -d '{
    "job_description": "Updated: Daily database backup with compression",
    "schedule_expression": "0 3 * * *",
    "is_active": false
  }' | jq .
```

## 🏗️ Architecture

### Data Flow Diagram
```
Client Request → FastAPI Router → JobSchedulerService → DatabaseConnection → PostgreSQL
                                        ↓
                                  APScheduler ← Job Execution
```

### Component Breakdown

1. **FastAPI Application** (`src/main.py`)
   - Application entry point
   - Lifespan management
   - Global exception handling

2. **Routers** (`src/routers/jobs.py`)
   - HTTP request handling
   - Input validation
   - Response formatting

3. **Services** (`src/services/jobScheduler.py`)
   - Business logic
   - Job scheduling with APScheduler
   - Database operations coordination

4. **Repositories** (`src/repositories/`)
   - Database abstraction layer
   - PostgreSQL connection management
   - Query execution

5. **Models** (`src/models/job.py`)
   - Pydantic data models
   - Request/Response schemas
   - Data validation

6. **Dependencies** (`src/dependencies/dependencies.py`)
   - Dependency injection
   - Configuration management
   - Singleton pattern implementation

## 🗄️ Database Schema

```sql
CREATE TABLE jobs (
    job_id SERIAL PRIMARY KEY,
    job_name VARCHAR(255) NOT NULL UNIQUE,
    job_description TEXT,
    job_type VARCHAR(50) NOT NULL,
    schedule_type VARCHAR(20) NOT NULL CHECK (schedule_type IN ('cron', 'interval')),
    schedule_expression VARCHAR(255) NOT NULL,
    is_active BOOLEAN DEFAULT TRUE,
    created_time TIMESTAMP WITH TIME ZONE DEFAULT NOW(),
    modified_time TIMESTAMP WITH TIME ZONE,
    last_run_timestamp TIMESTAMP WITH TIME ZONE,
    next_run_timestamp TIMESTAMP WITH TIME ZONE
);
```

## 📅 Schedule Expression Examples

### CRON Expressions
| Expression | Description |
|------------|-------------|
| `0 9 * * 1` | Every Monday at 9:00 AM |
| `0 2 * * *` | Every day at 2:00 AM |
| `0 */6 * * *` | Every 6 hours |
| `0 0 1 * *` | First day of every month at midnight |
| `0 9 * * 1-5` | Every weekday at 9:00 AM |

### Interval Expressions
| Expression | Description |
|------------|-------------|
| `30s` | Every 30 seconds |
| `5m` | Every 5 minutes |
| `1h` | Every hour |
| `2d` | Every 2 days |
| `3600` | Every 3600 seconds (1 hour) |

## 🧪 Testing

### Manual Testing Script
```bash
#!/bin/bash
# test_api.sh

BASE_URL="http://localhost:8000"

echo "=== Job Scheduler API Testing ==="

# Health check
echo "1. Health Check..."
curl -X GET "$BASE_URL/health" | jq .

# Get all jobs
echo -e "\n2. Get all jobs..."
curl -X GET "$BASE_URL/api/v1/jobs/" | jq .

# Create CRON job
echo -e "\n3. Create CRON job..."
JOB1_RESPONSE=$(curl -s -X POST "$BASE_URL/api/v1/jobs/" \
  -H "Content-Type: application/json" \
  -d '{
    "job_name": "Test CRON Job",
    "job_description": "Test weekly report",
    "job_type": "report",
    "schedule_type": "cron",
    "schedule_expression": "0 9 * * 1",
    "is_active": true
  }')
echo $JOB1_RESPONSE | jq .
JOB1_ID=$(echo $JOB1_RESPONSE | jq -r '.job_id')

# Create interval job
echo -e "\n4. Create interval job..."
curl -X POST "$BASE_URL/api/v1/jobs/" \
  -H "Content-Type: application/json" \
  -d '{
    "job_name": "Test Interval Job",
    "job_description": "Test health check",
    "job_type": "health_check",
    "schedule_type": "interval",
    "schedule_expression": "30s",
    "is_active": true
  }' | jq .

# Update job
echo -e "\n5. Update job..."
curl -X PUT "$BASE_URL/api/v1/jobs/$JOB1_ID" \
  -H "Content-Type: application/json" \
  -d '{
    "is_active": false
  }' | jq .

echo -e "\n=== Testing Complete ==="
```

### Run the test script:
```bash
chmod +x test_api.sh
./test_api.sh
```

## 📊 Monitoring

### Application Logs
The application provides comprehensive logging:

```bash
# View application logs
tail -f scheduler.log

# Expected log output:
2024-01-15 10:30:00 - scheduler_service - INFO - Job scheduler started
2024-01-15 10:30:05 - scheduler_service - INFO - Job Weekly Report scheduled successfully
2024-01-15 10:30:30 - scheduler_service - INFO - Executing job: System Health Monitor
```

### Health Check Monitoring
```bash
# Monitor health status
watch -n 5 'curl -s http://localhost:8000/health | jq .'
```

## 🔧 Development

### Project Structure
```
scheduler-microservice/
├── src/
│   ├── main.py                 # Application entry point
│   ├── dependencies/
│   │   └── dependencies.py     # Dependency injection
│   ├── models/
│   │   └── job.py             # Pydantic models
│   ├── repositories/
│   │   ├── IDbConnection.py   # Database interface
│   │   └── PostgreSQLConnection.py
│   ├── routers/
│   │   └── jobs.py            # API routes
│   └── services/
│       └── jobScheduler.py    # Business logic
├── sql/
│   └── init.sql              # Database initialization
├── docker-compose.yml        # Docker services
├── .env                      # Environment variables
├── requirement.txt          # Python dependencies
└── readMe.md                # This file
```



## 🆘 Troubleshooting

### Common Issues

1. **Database Connection Error**
   ```bash
   # Check if PostgreSQL is running
   docker-compose ps
   
   # Restart PostgreSQL
   docker-compose restart postgres
   ```

2. **Port Already in Use**
   ```bash
   # Check what's using port 8000
   lsof -i :8000
   
   # Kill the process or use a different port
   uvicorn src.main:app --host 0.0.0.0 --port 8001
   ```

3. **Permission Denied for Database**
   ```bash
   # Reset database
   docker-compose down -v
   docker-compose up -d postgres
   ```

### Debug Mode
Enable debug logging by setting the log level:
```python
# In dependencies.py
logging.basicConfig(level=logging.DEBUG)
```