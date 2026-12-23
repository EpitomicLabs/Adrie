-- One proxy may serve one account per platform (spec 2026-12-23), as one home address does. Two
-- accounts of the same platform still never share one: the platform could link them.
-- Rollback: older images run on this constraint. Give each account its own proxy before restoring
-- UNIQUE (proxy_id).

ALTER TABLE source_accounts DROP CONSTRAINT source_accounts_proxy_id_key,
    ADD CONSTRAINT source_accounts_platform_proxy_id_key UNIQUE (platform, proxy_id);
