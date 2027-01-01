-- The people a narration names (spec 2026-12-31 person cut-outs): their faces, the operator's
-- choice of which face belongs to which name, and the pictures made from it.
-- Rollback: older images do not read this column.

ALTER TABLE narrations ADD COLUMN people JSONB;
