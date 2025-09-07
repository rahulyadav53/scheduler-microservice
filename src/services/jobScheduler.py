import asyncio
import logging
from datetime import datetime, timedelta
from typing import List, Optional
from croniter import croniter
from apscheduler.schedulers.asyncio import AsyncIOScheduler
from apscheduler.triggers.cron import CronTrigger
from apscheduler.triggers.interval import IntervalTrigger
from apscheduler.jobstores.memory import MemoryJobStore
import re

from src.models.job import Job, JobCreate, JobUpdate, ScheduleType
from src.repositories.IDbConnection import IDbConnection


class JobSchedulerService:
    
    def __init__(self, db_connection: IDbConnection):
        self.db = db_connection
        self.scheduler = AsyncIOScheduler()
        self.scheduler.add_jobstore(MemoryJobStore(), 'default')
        self.logger = logging.getLogger(__name__)
        self._is_running = False
    
    async def start_scheduler(self):
        if not self._is_running:
            self.scheduler.start()
            self._is_running = True
            self.logger.info("Job scheduler started")
            
            await self._load_jobs_from_database()
    
    async def stop_scheduler(self):
        if self._is_running:
            self.scheduler.shutdown()
            self._is_running = False
            self.logger.info("Job scheduler stopped")
    
    async def get_all_jobs(self) -> List[Job]:
        try:
            query = """
                SELECT job_id, job_name, job_description, job_type, schedule_type,
                       schedule_expression, is_active, created_time, modified_time,
                       last_run_timestamp, next_run_timestamp
                FROM jobs
                ORDER BY created_time DESC
            """
            
            self.logger.debug("Executing get_all_jobs query")
            results = await self.db.execute_query(query)
            jobs = [Job(**row) for row in results]
            
            self.logger.info(f"Retrieved {len(jobs)} jobs from database")
            return jobs
            
        except Exception as e:
            self.logger.error(f"Error fetching jobs: {e}")
            raise Exception(f"Failed to fetch jobs: {str(e)}")
    
    async def get_job_by_id(self, job_id: int) -> Optional[Job]:
        try:
            query = """
                SELECT job_id, job_name, job_description, job_type, schedule_type,
                       schedule_expression, is_active, created_time, modified_time,
                       last_run_timestamp, next_run_timestamp
                FROM jobs
                WHERE job_id = $1
            """
            
            self.logger.debug(f"Fetching job with ID: {job_id}")
            result = await self.db.execute_single(query, job_id)
            
            if result:
                job = Job(**result)
                self.logger.info(f"Found job: {job.job_name}")
                return job
            else:
                self.logger.warning(f"Job with ID {job_id} not found")
                return None
            
        except Exception as e:
            self.logger.error(f"Error fetching job {job_id}: {e}")
            raise Exception(f"Failed to fetch job {job_id}: {str(e)}")
    
    async def create_job(self, job_data: JobCreate) -> Job:
        try:
            # Validate schedule expression
            next_run = self._calculate_next_run(job_data.schedule_type, job_data.schedule_expression)
            current_time = datetime.timestamp.utcnow()
            
            # Check if job name already exists
            existing_job = await self._get_job_by_name(job_data.job_name)
            if existing_job:
                raise ValueError(f"Job with name '{job_data.job_name}' already exists")
            
            # Insert job into database
            query = """
                INSERT INTO jobs (
                    job_name, job_description, job_type, schedule_type, 
                    schedule_expression, is_active, created_time, next_run_timestamp
                )
                VALUES ($1, $2, $3, $4, $5, $6, $7, $8)
                RETURNING job_id, job_name, job_description, job_type, schedule_type,
                         schedule_expression, is_active, created_time, modified_time,
                         last_run_timestamp, next_run_timestamp
            """
            
            params = [
                job_data.job_name,
                job_data.job_description,
                job_data.job_type,
                job_data.schedule_type.value,
                job_data.schedule_expression,
                job_data.is_active,
                current_time,
                next_run
            ]
            
            self.logger.debug(f"Creating job: {job_data.job_name}")
            result = await self.db.execute_single(query, *params)
            
            if not result:
                raise Exception("Failed to create job - no result returned")
            
            job = Job(**result)
            
            # Schedule the job if it's active
            if job.is_active:
                await self._schedule_job(job)
            
            self.logger.info(f"Job created successfully: {job.job_name} (ID: {job.job_id})")
            return job
            
        except ValueError as ve:
            self.logger.error(f"Validation error creating job: {ve}")
            raise ve
        except Exception as e:
            self.logger.error(f"Error creating job: {e}")
            raise Exception(f"Failed to create job: {str(e)}")
    
    async def update_job(self, job_id: int, job_data: JobUpdate) -> Optional[Job]:
        """Update an existing job"""
        try:
            # Check if job exists
            existing_job = await self.get_job_by_id(job_id)
            if not existing_job:
                return None
            
            # Build dynamic update query
            update_fields = []
            params = []
            param_count = 1
            
            if job_data.job_name is not None:
                # Check if new name already exists (excluding current job)
                name_check_job = await self._get_job_by_name(job_data.job_name)
                if name_check_job and name_check_job.job_id != job_id:
                    raise ValueError(f"Job with name '{job_data.job_name}' already exists")
                
                update_fields.append(f"job_name = ${param_count}")
                params.append(job_data.job_name)
                param_count += 1
            
            if job_data.job_description is not None:
                update_fields.append(f"job_description = ${param_count}")
                params.append(job_data.job_description)
                param_count += 1
            
            if job_data.job_type is not None:
                update_fields.append(f"job_type = ${param_count}")
                params.append(job_data.job_type)
                param_count += 1
            
            if job_data.schedule_type is not None:
                update_fields.append(f"schedule_type = ${param_count}")
                params.append(job_data.schedule_type.value)
                param_count += 1
            
            if job_data.schedule_expression is not None:
                update_fields.append(f"schedule_expression = ${param_count}")
                params.append(job_data.schedule_expression)
                param_count += 1
            
            if job_data.is_active is not None:
                update_fields.append(f"is_active = ${param_count}")
                params.append(job_data.is_active)
                param_count += 1
            
            if not update_fields:
                # No fields to update
                return existing_job
            
            # Always update modified_time
            update_fields.append(f"modified_time = ${param_count}")
            params.append(datetime.utcnow())
            param_count += 1
            
            # Calculate new next run if schedule changed
            if job_data.schedule_type is not None or job_data.schedule_expression is not None:
                schedule_type = job_data.schedule_type or existing_job.schedule_type
                schedule_expression = job_data.schedule_expression or existing_job.schedule_expression
                next_run = self._calculate_next_run(schedule_type, schedule_expression)
                update_fields.append(f"next_run_timestamp = ${param_count}")
                params.append(next_run)
                param_count += 1
            
            params.append(job_id)  # Add job_id for WHERE clause
            
            query = f"""
                UPDATE jobs 
                SET {', '.join(update_fields)}
                WHERE job_id = ${param_count}
                RETURNING job_id, job_name, job_description, job_type, schedule_type,
                         schedule_expression, is_active, created_time, modified_time,
                         last_run_timestamp, next_run_timestamp
            """
            
            result = await self.db.execute_single(query, *params)
            
            if result:
                job = Job(**result)
                # Reschedule the job
                await self._reschedule_job(job)
                self.logger.info(f"Job updated successfully: {job.job_name}")
                return job
            
            return None
            
        except ValueError as ve:
            self.logger.error(f"Validation error updating job {job_id}: {ve}")
            raise ve
        except Exception as e:
            self.logger.error(f"Error updating job {job_id}: {e}")
            raise Exception(f"Failed to update job {job_id}: {str(e)}")
    
    async def _get_job_by_name(self, job_name: str) -> Optional[Job]:
        """Get job by name (helper method)"""
        try:
            query = """
                SELECT job_id, job_name, job_description, job_type, schedule_type,
                       schedule_expression, is_active, created_time, modified_time,
                       last_run_timestamp, next_run_timestamp
                FROM jobs
                WHERE job_name = $1
            """
            
            result = await self.db.execute_single(query, job_name)
            return Job(**result) if result else None
            
        except Exception:
            return None
    
    async def _load_jobs_from_database(self):
        """Load and schedule all active jobs from database"""
        try:
            jobs = await self.get_all_jobs()
            for job in jobs:
                if job.is_active:
                    await self._schedule_job(job)
            
            self.logger.info(f"Loaded {len([j for j in jobs if j.is_active])} active jobs")
            
        except Exception as e:
            self.logger.error(f"Error loading jobs from database: {e}")
    
    async def _schedule_job(self, job: Job):
        """Schedule a job with the scheduler"""
        try:
            if job.schedule_type == ScheduleType.CRON:
                trigger = CronTrigger.from_crontab(job.schedule_expression)
            elif job.schedule_type == ScheduleType.INTERVAL:
                trigger = self._parse_interval_trigger(job.schedule_expression)
            else:
                self.logger.error(f"Unsupported schedule type: {job.schedule_type}")
                return
            
            self.scheduler.add_job(
                self._execute_job,
                trigger=trigger,
                id=str(job.job_id),
                args=[job.job_id],
                replace_existing=True,
                max_instances=1
            )
            
            self.logger.info(f"Job {job.job_name} scheduled successfully")
            
        except Exception as e:
            self.logger.error(f"Error scheduling job {job.job_name}: {e}")
    
    async def _reschedule_job(self, job: Job):
        """Reschedule an existing job"""
        try:
            # Remove existing job
            try:
                self.scheduler.remove_job(str(job.job_id))
            except:
                pass
            
            # Schedule with new parameters
            if job.is_active:
                await self._schedule_job(job)
            
        except Exception as e:
            self.logger.error(f"Error rescheduling job {job.job_name}: {e}")
    
    async def _execute_job(self, job_id: int):
        """Execute a scheduled job"""
        try:
            job = await self.get_job_by_id(job_id)
            if not job or not job.is_active:
                return
            
            self.logger.info(f"Executing job: {job.job_name}")
            
            # Update last run timestamp
            current_time = datetime.utcnow()
            next_run = self._calculate_next_run(job.schedule_type, job.schedule_expression)
            
            query = """
                UPDATE jobs 
                SET last_run_timestamp = $1, next_run_timestamp = $2
                WHERE job_id = $3
            """
            
            await self.db.execute_command(query, current_time, next_run, job_id)
            
            # Perform job work
            await self._perform_job_work(job)
            
            self.logger.info(f"Job {job.job_name} executed successfully")
            
        except Exception as e:
            self.logger.error(f"Error executing job {job_id}: {e}")
    
    async def _perform_job_work(self, job: Job):
        """Perform the actual work for a job"""
        # Simulate work based on job type
        if job.job_type == "email":
            await asyncio.sleep(2)
            self.logger.info(f"Email sent for job: {job.job_name}")
        elif job.job_type == "data_processing":
            await asyncio.sleep(5)
            self.logger.info(f"Data processed for job: {job.job_name}")
        elif job.job_type == "cleanup":
            await asyncio.sleep(1)
            self.logger.info(f"Cleanup completed for job: {job.job_name}")
        else:
            await asyncio.sleep(1)
            self.logger.info(f"Executed generic job: {job.job_name}")
    
    def _calculate_next_run(self, schedule_type: ScheduleType, schedule_expression: str) -> datetime:
        """Calculate the next run time for a job"""
        now = datetime.utcnow()
        
        if schedule_type == ScheduleType.CRON:
            cron = croniter(schedule_expression, now)
            return cron.get_next(datetime)
        elif schedule_type == ScheduleType.INTERVAL:
            interval_seconds = self._parse_interval_seconds(schedule_expression)
            return now + timedelta(seconds=interval_seconds)
        else:
            raise ValueError(f"Unsupported schedule type: {schedule_type}")
    
    def _parse_interval_trigger(self, expression: str) -> IntervalTrigger:
        """Parse interval expression and return IntervalTrigger"""
        seconds = self._parse_interval_seconds(expression)
        return IntervalTrigger(seconds=seconds)
    
    def _parse_interval_seconds(self, expression: str) -> int:
        """Parse interval expression to seconds"""
        expression = expression.strip().lower()
        
        if expression.endswith('s'):
            return int(expression[:-1])
        elif expression.endswith('m'):
            return int(expression[:-1]) * 60
        elif expression.endswith('h'):
            return int(expression[:-1]) * 3600
        elif expression.endswith('d'):
            return int(expression[:-1]) * 86400
        else:
            return int(expression)