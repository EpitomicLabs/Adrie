-- Spoken title rollback (feat/spoken-title): run this BEFORE restoring any image older than the
-- spoken title. Those images refuse keys they do not know, so a narration, draft or style that
-- used the spoken title could not be opened. Rows that never used it are not touched.
--
-- 1. Let no narration run or wait for approval; then stop the api and the worker.
-- 2. Run from WSL (local) or on the server, against the editor database:
--
--     docker compose -f compose.local.yml exec -T editor-postgresql \
--         psql -U thoth_editor -d thoth_editor -v ON_ERROR_STOP=1 \
--         < scripts/ops/spoken-title-rollback.sql
--
-- 3. Restore the older image.
--
-- It is one transaction: it copies every affected row into a backup table, then removes the new
-- keys. A second run fails on the backup tables and changes nothing; rename them to run it again.
--
-- What the older image shows: the voice and every cut stay, and the opening sentence is drawn as
-- a caption, without its coloured word. The old title at the top stays hidden until it is shown
-- again by hand in Studio. A new voice for such a draft on the older image keeps that caption beside
-- its own: delete the clip_title_narration_ clip in Studio first.
--
-- After rolling forward again, a row nobody changed since can be put back, for example:
--
--     UPDATE edit_document_revisions d SET document_json = b.document_json
--       FROM edit_document_revisions_title_backup b
--      WHERE (d.document_id, d.revision) = (b.document_id, b.revision);

BEGIN;

-- jsonb prints one fixed form: a word's "accent" always stands before its "from_frame", and a
-- quote inside a stored text is escaped, so this can match only the key itself.
CREATE TABLE edit_document_revisions_title_backup AS
    SELECT * FROM edit_document_revisions
     WHERE document_json::text LIKE '%"accent": true, %'
        OR (document_json #>> '{style,template_id}', document_json #>> '{style,revision}')
           IN (('style_a', '4'), ('style_b', '3'));

CREATE TABLE narrations_title_backup AS
    SELECT * FROM narrations
     WHERE script ?| array['opening', 'accent', 'opening_choices', 'accusation', 'disputed']
        OR previous -> 'script' ?| array['opening', 'accent', 'opening_choices', 'accusation', 'disputed'];

CREATE TABLE style_templates_title_backup AS
    SELECT * FROM style_templates WHERE body -> 'narration' ? 'spoken_title';

CREATE TABLE gallery_items_title_backup AS
    SELECT * FROM gallery_items
     WHERE kind = 'style_template' AND payload::jsonb -> 'narration' ? 'spoken_title';

UPDATE edit_document_revisions
   SET document_json = replace(document_json::text, '"accent": true, ', '')::jsonb
 WHERE document_json::text LIKE '%"accent": true, %';

-- The older image's own built-in styles are one revision back; Studio's preview compares them.
UPDATE edit_document_revisions
   SET document_json = jsonb_set(document_json, '{style,revision}', '3')
 WHERE document_json #>> '{style,template_id}' = 'style_a'
   AND document_json #>> '{style,revision}' = '4';
UPDATE edit_document_revisions
   SET document_json = jsonb_set(document_json, '{style,revision}', '2')
 WHERE document_json #>> '{style,template_id}' = 'style_b'
   AND document_json #>> '{style,revision}' = '3';

UPDATE narrations
   SET script = script - 'opening' - 'accent' - 'opening_choices' - 'accusation' - 'disputed'
 WHERE script ?| array['opening', 'accent', 'opening_choices', 'accusation', 'disputed'];
UPDATE narrations
   SET previous = jsonb_set(previous, '{script}',
           (previous -> 'script') - 'opening' - 'accent' - 'opening_choices' - 'accusation' - 'disputed')
 WHERE previous -> 'script' ?| array['opening', 'accent', 'opening_choices', 'accusation', 'disputed'];

UPDATE style_templates SET body = body #- '{narration,spoken_title}'
 WHERE body -> 'narration' ? 'spoken_title';
UPDATE gallery_items SET payload = payload::jsonb #- '{narration,spoken_title}'
 WHERE kind = 'style_template' AND payload::jsonb -> 'narration' ? 'spoken_title';

COMMIT;
