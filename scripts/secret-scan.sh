#!/usr/bin/env bash
# One secret-scan rule set for the pre-commit hook and CI (the backstop the
# README promises). File-name and content rules block keys, tokens and .env
# files; the hook scans staged files, CI scans the HEAD tree with the same rules.
# Install the hook once per clone: git config core.hooksPath .githooks

set -u

mode=--staged
case "${1:-}" in
  --staged|--tracked) mode=$1 ;;
  "") ;;
  *) echo "usage: $0 [--staged|--tracked]" >&2; exit 2 ;;
esac

root=$(git rev-parse --show-toplevel 2>/dev/null) || {
  echo "secret-scan: not in a git repository" >&2
  exit 2
}
cd "$root" || exit 2

hits=()
fail=0

is_example_env() {
  case "${1##*/}" in
    .env.example|.env.sample|.env.template) return 0 ;;
    *) return 1 ;;
  esac
}

# Filename rules (case-insensitive extended regex).
name_rules=(
  '\.env($|\.)'
  '\.(pem|key|p12|pfx|jks|keystore|kdbx)$'
  '(^|/)(credentials|secrets?)\.(json|ya?ml|toml|ini|properties|txt)$'
  '(^|/)\.netrc$'
)

# Content rules: "<label>|<extended regex>", matched case-insensitively.
# Placeholder-heavy rules are skipped for committed .env examples.
content_rules=(
  'private-key|-----BEGIN [A-Z ]*PRIVATE KEY-----'
  'aws-key-id|(AKIA|ASIA)[0-9A-Z]{16}'
  "aws-secret-key|(aws_)?secret_?access_?key[\"']?[[:space:]]*[:=][[:space:]]*[\"']?[A-Za-z0-9/+=]{40}"
  'github-token|gh[pousr]_[A-Za-z0-9]{36}|github_pat_[A-Za-z0-9_]{30,}'
  'slack-token|xox[baprs]-[A-Za-z0-9-]{10,}'
  'anthropic-key|sk-ant-[A-Za-z0-9_-]{20,}'
  'openai-key|sk-[A-Za-z0-9]{32,}'
  'google-api-key|AIza[0-9A-Za-z_-]{35}'
  'connection-string|(postgres(ql)?|mysql|mongodb(\+srv)?|redis|amqp)://[^/[:space:]:@]+:[^/[:space:]@]+@'
  'jwt|eyJ[A-Za-z0-9_-]{15,}\.[A-Za-z0-9_-]{15,}\.[A-Za-z0-9_-]{10,}'
  "secret-assignment|(api[_-]?key|apikey|secret[_-]?key|access[_-]?token|auth[_-]?token|password|passwd|client[_-]?secret)[[:space:]]*[:=][[:space:]]*[\"']?[^[:space:][:cntrl:]]{20,}"
)
example_skip=" connection-string jwt secret-assignment "

tmp=$(mktemp) || { echo "secret-scan: cannot create temp file" >&2; exit 2; }
trap 'rm -f "$tmp"' EXIT

if [ "$mode" = --staged ]; then
  git diff --cached --name-only --diff-filter=ACMR -z > "$tmp" || {
    echo "secret-scan: cannot list staged files" >&2
    exit 2
  }
else
  git ls-files -z > "$tmp" || {
    echo "secret-scan: cannot list tracked files" >&2
    exit 2
  }
fi

while IFS= read -r -d '' file; do
  # An ignored file only reaches the index through `git add -f`; tracked files
  # that match a pattern (fixtures, examples) stay editable.
  if [ "$mode" = --staged ] && git check-ignore -q --no-index -- "$file" &&
    ! git cat-file -e "HEAD:$file" 2>/dev/null; then
    hits+=("$file — ignored-file (staged with git add -f?)")
    fail=1
    continue
  fi

  is_example=0
  if is_example_env "$file"; then
    is_example=1
  else
    for rule in "${name_rules[@]}"; do
      if printf '%s' "$file" | grep -Eiq -- "$rule"; then
        hits+=("$file — file-name rule")
        fail=1
        break
      fi
    done
  fi

  # Read the blob once; an unreadable path must not pass silently.
  if [ "$mode" = --staged ]; then
    spec=":$file"
    unreadable="unreadable staged content (refusing to commit)"
  else
    spec="HEAD:$file"
    unreadable="unreadable tracked content (refusing to pass)"
  fi
  if ! content=$(git show "$spec" 2>/dev/null); then
    hits+=("$file — $unreadable")
    fail=1
    continue
  fi

  for entry in "${content_rules[@]}"; do
    label=${entry%%|*}
    regex=${entry#*|}
    if [ "$is_example" -eq 1 ] && [[ "$example_skip" == *" $label "* ]]; then
      continue
    fi
    if printf '%s' "$content" | grep -Eiaq -- "$regex"; then
      hits+=("$file — $label")
      fail=1
    fi
  done
done < "$tmp"

if [ "$fail" -ne 0 ]; then
  echo ""
  if [ "$mode" = --staged ]; then
    echo "COMMIT BLOCKED: possible secrets staged for commit:"
  else
    echo "SECRET SCAN FAILED: possible secrets in tracked files:"
  fi
  for h in "${hits[@]}"; do
    echo "  $h"
  done
  echo ""
  if [ "$mode" = --staged ]; then
    echo "Remove it from the index (git restore --staged <file>), keep the value in an"
    echo "environment variable or the OS keychain, and add the file to .gitignore."
    echo "If the secret was real, rotate it before anything else."
    echo "Bypass only in a true emergency: git commit --no-verify"
  else
    echo "If the secret was real, rotate it before anything else, then remove it"
    echo "from the tree and rewrite history; .gitignore does not untrack a"
    echo "committed file."
  fi
  exit 1
fi
