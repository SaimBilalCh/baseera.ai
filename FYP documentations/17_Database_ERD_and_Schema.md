# Database Schema

## 1. Overview
PostgreSQL database with SQLAlchemy ORM (async). Schema auto-created at startup via `Base.metadata.create_all()`. No migration framework (Alembic) — schema changes require manual intervention.

ERD: [Rendered diagram](diagrams/13_erd.svg) ([PlantUML source](diagrams/13_erd.puml)).

## 2. Tables

### 2.1 users
| Column | Type | Constraints | Description |
|--------|------|-------------|-------------|
| id | INTEGER | PRIMARY KEY, indexed | Surrogate database key |
| uid | VARCHAR | UNIQUE, indexed, NOT NULL | Application/session user identifier |
| email | VARCHAR | UNIQUE, indexed, NOT NULL | Account email |
| password_hash | TEXT | nullable | Password hash; null for Google OAuth users |
| name | VARCHAR | nullable | Display name |
| picture | TEXT | nullable | Profile picture URL |
| provider | VARCHAR | default "password" | password or google |
| google_id | VARCHAR | UNIQUE, indexed, nullable | Google profile identifier |
| created_at | TIMESTAMP | default utcnow() | Account creation time |

### 2.1 jobs
| Column | Type | Constraints | Description |
|--------|------|-------------|-------------|
| job_id | VARCHAR | PRIMARY KEY, indexed | UUID per analysis request |
| uid | VARCHAR | unique, indexed | Application user identifier |
| email | VARCHAR | unique, indexed | Account email |
| password_hash | TEXT | nullable | Password hash; null for Google users |
| name | VARCHAR | nullable | Display name |
| picture | TEXT | nullable | Google profile picture URL |
| provider | VARCHAR | default password | password or google |
| google_id | VARCHAR | unique, nullable | Google subject identifier |
| created_at | TIMESTAMP | default utcnow() | Account creation time |
| status | VARCHAR | default "processing" | processing → completed → saved/discarded |
| created_at | TIMESTAMP | default utcnow() | Creation timestamp |

### 2.2 saved_reports
| Column | Type | Constraints | Description |
|--------|------|-------------|-------------|
| id | INTEGER | PRIMARY KEY, auto-increment | Surrogate key |
| user_id | VARCHAR | nullable, indexed | Application UID in users.uid (no database FK) |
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
| audio_analysis | JSON | nullable | Background audio detector result |
| ai_explanation | JSON | nullable | Generated explanation payload |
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

## 7. Reviews Table
| Column | Type | Constraints | Description |
|--------|------|-------------|-------------|
| id | INTEGER | PRIMARY KEY, indexed | Review identifier |
| user_id | VARCHAR | nullable, indexed | Application UID; no database FK |
| email | VARCHAR | nullable | Snapshot of submitting email |
| name | VARCHAR | nullable | Snapshot of submitting name |
| rating | INTEGER | NOT NULL | Submitted rating |
| comment | TEXT | NOT NULL | Review text |
| created_at | TIMESTAMP | default utcnow() | Submission time |

## 8. Relationship Constraints
The ORM models do not declare formal foreign-key columns. `saved_reports.job_id` is unique and logically associated with `jobs.job_id`, and `user_id` values logically refer to `users.uid`. These associations are enforced in application queries; PostgreSQL has no foreign-key constraint for them.
