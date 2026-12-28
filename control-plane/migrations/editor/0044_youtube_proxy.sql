-- YouTube is read without an account (operator, 2026-12-28), so its proxy belongs to the platform.
-- It starts with the proxy its account had, the address signed-out requests already use. The
-- account itself stays until the operator deletes it.
-- Rollback: older images do not read this column; they use the account's proxy again.

ALTER TABLE source_account_policies
    ADD COLUMN proxy_id UUID REFERENCES source_proxies (id) ON DELETE RESTRICT;

INSERT INTO source_account_policies (platform, mode, proxy_id)
SELECT platform, 'fallback', proxy_id
FROM source_accounts
WHERE platform = 'youtube' AND proxy_id IS NOT NULL
ORDER BY label
LIMIT 1
ON CONFLICT (platform) DO UPDATE SET proxy_id = EXCLUDED.proxy_id;
