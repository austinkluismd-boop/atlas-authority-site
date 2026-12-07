#!/usr/bin/env bash
# Deploy the Atlas interest-form API (stack atlas-interest-form, account agent-prod, us-east-2).
# 1) unit tests  2) CloudFormation stack  3) function code  4) live smoke test (bot-honeypot path: stores nothing).
set -euo pipefail
PROFILE="${PROFILE:-agent-prod}"
REGION="${REGION:-us-east-2}"
STACK=atlas-interest-form
HERE="$(cd "$(dirname "$0")" && pwd)"
cd "$HERE"

python3 -m pytest -q test_handler.py

SALT_ARGS=()
if ! aws cloudformation describe-stacks --stack-name "$STACK" --profile "$PROFILE" --region "$REGION" >/dev/null 2>&1; then
  SALT_ARGS=(--parameter-overrides "IpSalt=$(python3 -c 'import secrets;print(secrets.token_hex(24))')")
else
  SALT_ARGS=(--parameter-overrides "IpSalt=$(aws lambda get-function-configuration --function-name atlas-interest-form \
    --profile "$PROFILE" --region "$REGION" --query Environment.Variables.IP_SALT --output text)")
fi
aws cloudformation deploy --stack-name "$STACK" --template-file template.yaml \
  --capabilities CAPABILITY_IAM --no-fail-on-empty-changeset \
  --profile "$PROFILE" --region "$REGION" "${SALT_ARGS[@]}"

rm -f /tmp/atlas-interest.zip && zip -q -j /tmp/atlas-interest.zip handler.py
aws lambda update-function-code --function-name atlas-interest-form --zip-file fileb:///tmp/atlas-interest.zip \
  --profile "$PROFILE" --region "$REGION" --query '[CodeSha256,LastUpdateStatus]' --output text
aws lambda wait function-updated --function-name atlas-interest-form --profile "$PROFILE" --region "$REGION"

URL=$(aws cloudformation describe-stacks --stack-name "$STACK" --profile "$PROFILE" --region "$REGION" \
  --query "Stacks[0].Outputs[?OutputKey=='FormUrl'].OutputValue" --output text)
echo "FormUrl: $URL"
# Smoke: honeypot filled -> 303 /thanks/, nothing stored, no email.
code=$(curl -s -o /dev/null -w '%{http_code} %{redirect_url}' -X POST "$URL" \
  -H 'content-type: application/x-www-form-urlencoded' \
  --data 'name=Smoke&email=smoke%40example.com&business=Smoke&industry=other&company_url=bot')
echo "smoke(honeypot): $code"
# GET must be refused
echo "smoke(GET): $(curl -s -o /dev/null -w '%{http_code}' "$URL")"
