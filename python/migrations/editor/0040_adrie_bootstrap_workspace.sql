-- Adrie rebrand (2026-12-19): 0013 seeded the bootstrap workspace as 'Thoth', and the dashboard shows
-- that name. Rename it only while it still has the seeded name, so a name someone chose stays.
-- Rollback: older images read the name as free text, so it may stay.

UPDATE workspaces SET name = 'Adrie' WHERE workspace_id = 'ws_bootstrap' AND name = 'Thoth';
