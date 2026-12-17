#!/usr/bin/env fish
# scripts/sync_secrets.fish
# Syncs all provider secrets: prompts for missing values, saves to .env, pushes to GitHub Secrets.

set -l keys MTN_SUBSCRIPTION_KEY MTN_API_USER MTN_API_KEY MTN_DISBURSEMENT_SUBSCRIPTION_KEY

if not test -f .env
    touch .env
end

for key in $keys
    set -l current (grep "^$key=" .env | string split -m 1 = | tail -n 1)
    if test -z "$current"
        echo "▶ $key is missing in .env"
        read -s -P "Paste $key: " value
        echo ""
        printf "%s=%s\n" $key $value >> .env
    else
        echo "✓ $key already in .env (not printing value)"
    end
    set -l val (grep "^$key=" .env | string split -m 1 = | tail -n 1)
    if test -n "$val"
        echo $val | gh secret set $key
        echo "→ pushed $key to GitHub Secrets"
    end
end

echo ""
echo "Done. GitHub secrets now:"
gh secret list
