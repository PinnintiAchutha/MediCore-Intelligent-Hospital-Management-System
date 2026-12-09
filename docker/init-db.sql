-- PostgreSQL initialization script for MediCore Enterprise Hospital Management System.
-- Configures extensions used for UUID generation, trigram clinical search, and pg_stat monitoring.

CREATE EXTENSION IF NOT EXISTS "uuid-ossp";
CREATE EXTENSION IF NOT EXISTS "pg_trgm";
CREATE EXTENSION IF NOT EXISTS "btree_gin";

DO $$
BEGIN
    IF NOT EXISTS (SELECT 1 FROM pg_roles WHERE rolname = 'medicore_readonly') THEN
        CREATE ROLE medicore_readonly NOLOGIN;
    END IF;
END
$$;

GRANT CONNECT ON DATABASE medicore TO medicore_readonly;
GRANT USAGE ON SCHEMA public TO medicore_readonly;
ALTER DEFAULT PRIVILEGES IN SCHEMA public GRANT SELECT ON TABLES TO medicore_readonly;
