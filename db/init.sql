-- PostgreSQL initialization script
-- Tables are created by SQLAlchemy on startup; this file handles extensions and roles.

CREATE EXTENSION IF NOT EXISTS "uuid-ossp";
CREATE EXTENSION IF NOT EXISTS "pg_trgm";

-- Ensure timezone
SET timezone = 'UTC';