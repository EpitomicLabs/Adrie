-- A Threads post with several videos offers its later ones as clips, like an Instagram or X post.
-- Rollback: older images run on this constraint; they never write a Threads candidate.

ALTER TABLE footage_candidates
    DROP CONSTRAINT footage_candidates_platform_check,
    ADD CONSTRAINT footage_candidates_platform_check
        CHECK (platform IN ('tiktok', 'youtube', 'x', 'instagram', 'threads'));
