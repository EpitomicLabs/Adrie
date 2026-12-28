-- Threads is searched for clips too, so its results are kept for a day like the other platforms'.
-- Rollback: older images run on this constraint; they never keep a Threads search.

ALTER TABLE footage_searches
    DROP CONSTRAINT footage_searches_platform_check,
    ADD CONSTRAINT footage_searches_platform_check
        CHECK (platform IN ('tiktok', 'youtube', 'x', 'threads'));
