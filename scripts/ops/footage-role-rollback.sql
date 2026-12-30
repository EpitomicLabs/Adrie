-- Before reverting to 523c943e, with draft writes paused. Preserve the first
-- pre-rollback inventory. Decisions and Content Set checksums are unchanged.
BEGIN;
CREATE TABLE IF NOT EXISTS footage_role_backup (
    project_id text NOT NULL,
    document_id text NOT NULL,
    inventory jsonb NOT NULL,
    PRIMARY KEY (project_id, document_id)
);

INSERT INTO footage_role_backup (project_id, document_id, inventory)
SELECT project_id, document_id, inventory
FROM studio_import_drafts
WHERE inventory @? '$[*].footage_role'
ON CONFLICT DO NOTHING;

UPDATE studio_import_drafts
SET inventory = (
    SELECT jsonb_agg(item - 'footage_role' ORDER BY ord)
    FROM jsonb_array_elements(inventory) WITH ORDINALITY AS entries(item, ord)
)
WHERE inventory @? '$[*].footage_role';
COMMIT;
