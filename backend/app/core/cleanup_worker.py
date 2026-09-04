import asyncio
import os
import shutil
import time
from datetime import datetime, timedelta
from sqlalchemy import select, update
from .database import AsyncSessionLocal
from .models import Job
from .config import settings

async def cleanup_unsaved_jobs():
    """
    Periodically checks for jobs that were started but never saved within 20 minutes.
    Deletes their uploads directory and marks them as discarded.
    """
    while True:
        try:
            async with AsyncSessionLocal() as db:
                # Find jobs older than 20 minutes that are not saved or already discarded
                cutoff = datetime.utcnow() - timedelta(minutes=20)
                stmt = select(Job).where(
                    Job.created_at < cutoff,
                    Job.status.not_in(["saved", "discarded"])
                )
                result = await db.execute(stmt)
                stale_jobs = result.scalars().all()

                for job in stale_jobs:
                    # 1. Attempt to delete files
                    # We search for directories containing job_id
                    try:
                        job_found = False
                        for entry in os.scandir(settings.BASE_VIDEO_DIR):
                            if entry.is_dir() and f"job_{job.job_id}" in entry.name:
                                shutil.rmtree(entry.path, ignore_errors=True)
                                print(f"[Cleanup] Deleted stale job directory: {entry.path}")
                                job_found = True
                        
                        # 2. Update status in DB
                        job.status = "discarded"
                        await db.commit()
                        if job_found:
                            print(f"[Cleanup] Marked job {job.job_id} as discarded.")

                    except Exception as e:
                        print(f"[Cleanup] Error processing job {job.job_id}: {str(e)}")
            
        except Exception as e:
            print(f"[Cleanup Worker] Critical error: {str(e)}")
        
        # Run every 5 minutes
        await asyncio.sleep(300)

def start_cleanup_worker():
    asyncio.create_task(cleanup_unsaved_jobs())
