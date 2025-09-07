from fastapi import APIRouter, HTTPException, Depends, status
from typing import List

from src.models.job import Job, JobCreate, JobUpdate
from src.services.jobScheduler import JobSchedulerService
from src.dependencies.dependencies import get_job_scheduler

router = APIRouter()


@router.get("/", response_model=List[Job])
async def get_all_jobs(scheduler: JobSchedulerService = Depends(get_job_scheduler)):
    try:
        jobs = await scheduler.get_all_jobs()
        return jobs
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Error fetching jobs: {str(e)}"
        )


@router.get("/{job_id}", response_model=Job)
async def get_job_by_id(
    job_id: int, 
    scheduler: JobSchedulerService = Depends(get_job_scheduler)
):
    try:
        job = await scheduler.get_job_by_id(job_id)
        if not job:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"Job with id {job_id} not found"
            )
        return job
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Error fetching job: {str(e)}"
        )


@router.post("/", response_model=Job, status_code=status.HTTP_201_CREATED)
async def create_job(
    job_data: JobCreate,
    scheduler: JobSchedulerService = Depends(get_job_scheduler)
):
    try:
        job = await scheduler.create_job(job_data)
        return job
    except ValueError as ve:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(ve)
        )
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Error creating job: {str(e)}"
        )


@router.patch("/{job_id}", response_model=Job)
async def update_job(
    job_id: int,
    job_data: JobUpdate,
    scheduler: JobSchedulerService = Depends(get_job_scheduler)
):
    try:
        job = await scheduler.update_job(job_id, job_data)
        if not job:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"Job with id {job_id} not found"
            )
        return job
    except ValueError as ve:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(ve)
        )
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Error updating job: {str(e)}"
        )