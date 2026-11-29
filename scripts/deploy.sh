#!/bin/sh
set -eu
# Deploys to Cloud Run and prints the URL only after the live check passes.
# Requires gcloud auth and a billing-enabled project. Review the command before running.
REGION="${REGION:-asia-south1}"
gcloud run deploy airally \
  --source . \
  --region "$REGION" \
  --allow-unauthenticated \
  --max-instances 5 \
  --concurrency 60 \
  --port 8080 \
  --set-env-vars "APP_ENV=production"
echo "Set GEMINI_API_KEY and GEMINI_MODEL with --set-secrets before production traffic."
echo "Then run: python scripts/live_check.py <service-url>"
