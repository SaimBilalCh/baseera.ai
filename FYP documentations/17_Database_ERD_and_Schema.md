# Database Schema

## 1. Overview
PostgreSQL database with SQLAlchemy ORM (async). Schema auto-created at startup via `Base.metadata.create_all()`. No migration framework (Alembic) — schema changes require manual intervention.

## 2. Tables

### 2.1 jobs
| Column | Type | Constraints | Description |
|--------|------|-------------|-------------|
| job_id | VARCHAR | PRIMARY KEY, indexed | UUID per analysis request |
| user_id | VARCHAR | nullable, indexed | Firebase UID |
| status | VARCHAR | default "processing" | processing → completed → saved/discarded |
| created_at | TIMESTAMP | default utcnow() | Creation timestamp |

### 2.2 saved_reports
| Column | Type | Constraints | Description |
|--------|------|-------------|-------------|
| id | INTEGER | PRIMARY KEY, auto-increment | Surrogate key |
| user_id | VARCHAR | nullable, indexed | Firebase UID |
| job_id | VARCHAR | UNIQUE, indexed | Logical FK to jobs.job_id |
| video_url | TEXT | nullable | Original video URL or "Unknown Source" |
| overall_score | FLOAT | NOT NULL | Manipulation score 0.0-1.0 |
| module_scores | JSON | NOT NULL | {deepfake, ai_gen, temporal} |
| module_explanations | JSON | NOT NULL | {overall, keyframes, fact_check} |
| fusion_flags | JSON | nullable | Detection flags array |
| verdict | VARCHAR | nullable | Fake/Real/AI-Generated/Uncertain |
| user_readable_verdict | VARCHAR | nullable | Human-readable verdict |
| confidence_level | VARCHAR | nullable | High/Medium/Low |
| thumbnail_url | TEXT | nullable | Video thumbnail path |
| created_at | TIMESTAMP | default utcnow() | Save timestamp |

## 3. Relationships
```
jobs.job_id (PK) ← saved_reports.job_id (UNIQUE)
```
- No formal FOREIGN KEY constraint at database level
- Enforced at application level
- When report saved → job status updated to "saved"
- When report deleted → associated job also deleted

## 4. Indexes
| Table | Column | Type |
|-------|--------|------|
| jobs | job_id | Primary Key |
| jobs | user_id | B-tree |
| saved_reports | id | Primary Key |
| saved_reports | job_id | UNIQUE B-tree |
| saved_reports | user_id | B-tree |

## 5. Schema Lifecycle
- Auto-created at server startup (`Base.metadata.create_all`)
- Idempotent — safe to run multiple times
- Cannot add columns to existing tables automatically
- No stored procedures, triggers, or views

## 6. Cleanup Worker
- Runs every 5 minutes
- Deletes upload directories for jobs > 20 minutes old
- Marks stale jobs as "discarded"
