\set ON_ERROR_STOP on

SELECT 'CREATE ROLE devcontinuity_owner LOGIN'
WHERE NOT EXISTS (SELECT FROM pg_roles WHERE rolname = 'devcontinuity_owner')
\gexec

SELECT 'CREATE ROLE devcontinuity_app LOGIN'
WHERE NOT EXISTS (SELECT FROM pg_roles WHERE rolname = 'devcontinuity_app')
\gexec

\echo 'Choose a password for devcontinuity_owner'
\password devcontinuity_owner
\echo 'Choose a DIFFERENT password for devcontinuity_app'
\password devcontinuity_app

SELECT 'CREATE DATABASE devcontinuity OWNER devcontinuity_owner ENCODING ''UTF8'' TEMPLATE template0'
WHERE NOT EXISTS (SELECT FROM pg_database WHERE datname = 'devcontinuity')
\gexec

REVOKE ALL ON DATABASE devcontinuity FROM PUBLIC;
GRANT CONNECT ON DATABASE devcontinuity TO devcontinuity_app;
ALTER DATABASE devcontinuity SET timezone TO 'UTC';

\connect devcontinuity

CREATE SCHEMA IF NOT EXISTS core AUTHORIZATION devcontinuity_owner;
GRANT USAGE ON SCHEMA core TO devcontinuity_app;

ALTER DEFAULT PRIVILEGES FOR ROLE devcontinuity_owner IN SCHEMA core
    GRANT SELECT, INSERT, UPDATE, DELETE ON TABLES TO devcontinuity_app;
ALTER DEFAULT PRIVILEGES FOR ROLE devcontinuity_owner IN SCHEMA core
    GRANT USAGE, SELECT ON SEQUENCES TO devcontinuity_app;

ALTER ROLE devcontinuity_owner IN DATABASE devcontinuity SET search_path = core;
ALTER ROLE devcontinuity_app IN DATABASE devcontinuity SET search_path = core;

\echo 'Database setup complete'
