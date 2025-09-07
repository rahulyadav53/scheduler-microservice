-- Create the jobs table
CREATE TABLE IF NOT EXISTS jobs (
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

-- Create indexes for better performance
CREATE INDEX IF NOT EXISTS idx_jobs_active ON jobs(is_active) WHERE is_active = TRUE;
CREATE INDEX IF NOT EXISTS idx_jobs_next_run ON jobs(next_run_timestamp) WHERE is_active = TRUE;
CREATE INDEX IF NOT EXISTS idx_jobs_type ON jobs(job_type);
CREATE INDEX IF NOT EXISTS idx_jobs_schedule_type ON jobs(schedule_type);

-- Insert sample data (optional)
INSERT INTO jobs (job_name, job_description, job_type, schedule_type, schedule_expression, is_active) 
VALUES 
    ('Daily Backup', 'Daily database backup', 'backup', 'cron', '0 2 * * *', true),
    ('Health Check', 'System health monitoring', 'monitoring', 'interval', '30s', true)
ON CONFLICT (job_name) DO NOTHING;

-- Grant permissions
GRANT ALL PRIVILEGES ON ALL TABLES IN SCHEMA public TO postgres;
GRANT ALL PRIVILEGES ON ALL SEQUENCES IN SCHEMA public TO postgres;