\echo '==== Apply schema, triggers and named queries ===='
\i schema/schema.sql
\i schema/trigger.sql
\i queries/recall_queries.sql

\echo '==== Run UC3: excursion_batches (cold room 2, 14 March 03:05–06:55) ===='
SELECT * FROM excursion_batches(2, '2026-03-14 03:05:00+01', '2026-03-14 06:55:00+01');

\echo '==== Run UC4: recall_trace for batch 511 ===='
SELECT * FROM recall_trace(511);
