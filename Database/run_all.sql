-- Run from this folder:  psql -U postgres -d VaxTrack_Project_Group4_BIT1102 -f run_all.sql
\set ON_ERROR_STOP on
\ir 01_create_tables.sql
\ir 02_indexes_functions_views.sql
\ir 03_triggers_procedure.sql
\ir 04_sample_data.sql
\set ON_ERROR_STOP off
\ir 05_queries.sql
\ir 06_tests.sql
