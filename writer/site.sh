# Builds the website, with the phone app in it, into ../site. wrangler runs this before every deploy (wrangler.jsonc).
set -e
cd "$(dirname "$0")/.."
export CI=1 EXPO_NO_TELEMETRY=1
(cd mobile && npm ci --no-audit --no-fund && SHOWME_BASE=/app npm run site)
python3 tools/build_site.py site --app mobile/dist
