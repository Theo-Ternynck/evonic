#!/usr/bin/env bash
# Deploy web/ to Vercel (requires: npx vercel login)
set -euo pipefail
cd "$(dirname "$0")/../web"
npx vercel deploy "$@"
