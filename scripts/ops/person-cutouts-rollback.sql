-- Person cut-outs rollback (feat/person-cutouts): run this BEFORE restoring any image older than
-- the pictures of named people. Those images refuse a style value they do not know, so a style
-- that a person saved with it could not be opened. Rows that never used it are not touched.
--
-- 1. Let no narration run or wait for approval: the older worker cannot continue one that the
--    newer worker began. Then stop the api and the worker.
-- 2. Run on the server, against the editor database:
--
--     docker compose -f compose.local.yml exec -T editor-postgresql \
--         psql -U thoth_editor -d thoth_editor -v ON_ERROR_STOP=1 \
--         < scripts/ops/person-cutouts-rollback.sql
--
-- 3. Restore the older image. Migration 0045 stays; the older image does not read its column.
--
-- It is one transaction: it copies every affected row into a backup table, then removes the new
-- value. A second run fails on the backup tables and changes nothing; rename them to run it again.
--
-- What the older image shows: a person already in a draft stays there as an ordinary clip. A new
-- voice on the older image does not move that clip, so delete it in Studio before the new voice.

BEGIN;

CREATE TABLE edit_document_revisions_people_backup AS
    SELECT * FROM edit_document_revisions
     WHERE document_json #>> '{style,template_id}' = 'style_a'
       AND document_json #>> '{style,revision}' = '6';

CREATE TABLE style_templates_people_backup AS
    SELECT * FROM style_templates WHERE body -> 'narration' ? 'show_people';

CREATE TABLE gallery_items_people_backup AS
    SELECT * FROM gallery_items
     WHERE kind = 'style_template' AND payload::jsonb -> 'narration' ? 'show_people';

-- The older image's own Style A is one revision back; Studio's preview compares them.
UPDATE edit_document_revisions
   SET document_json = jsonb_set(document_json, '{style,revision}', '5')
 WHERE document_json #>> '{style,template_id}' = 'style_a'
   AND document_json #>> '{style,revision}' = '6';

UPDATE style_templates SET body = body #- '{narration,show_people}'
 WHERE body -> 'narration' ? 'show_people';
UPDATE gallery_items SET payload = payload::jsonb #- '{narration,show_people}'
 WHERE kind = 'style_template' AND payload::jsonb -> 'narration' ? 'show_people';

COMMIT;
