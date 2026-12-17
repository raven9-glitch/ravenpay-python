#!/usr/bin/env fish
# RavenPay one-shot check, commit, tag, release helper

echo "▶ 1. Running checks..."
ruff check src tests; or begin; echo "❌ ruff failed"; exit 1; end
mypy src; or begin; echo "❌ mypy failed"; exit 1; end
pytest -q; or begin; echo "❌ pytest failed"; exit 1; end

echo "✅ All checks passed!"
set -l tag $argv[1]
if test -z "$tag"
    echo "Usage: fish scripts/release.fish v0.1.1"
    exit 1
end

echo "▶ 2. Committing and pushing..."
git add -A
git commit -m "chore: release $tag"; or true
git push

echo "▶ 3. Tagging and releasing $tag..."
git tag -a $tag -m "Release $tag"
git push origin $tag
gh release create $tag --title "Release $tag" --notes "Automated release $tag"

echo "▶ 4. Watching GitHub Actions..."
gh run list --limit 3
