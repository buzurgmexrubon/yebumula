#!/usr/bin/env bash
# Tests for the secret guard: .githooks/pre-commit (staged mode) and the CI
# backstop scripts/secret-scan.sh --tracked. Uses throwaway indexes, blobs and a
# throwaway repo; the real index and worktree are never touched.
# Run: scripts/test-pre-commit.sh
set -u

root=$(cd "$(dirname "$0")/.." && pwd)
hook="$root/.githooks/pre-commit"
tmp=$(mktemp -d)
trap 'rm -rf "$tmp"' EXIT
export GIT_INDEX_FILE="$tmp/index"

pass=0
fail=0

reset_index() { git read-tree --empty; }

stage() { # <path> <content>
  local blob
  blob=$(printf '%s' "$2" | git hash-object -w --stdin)
  git update-index --add --cacheinfo "100644,$blob,$1"
}

check() { # <name> <expected-exit>
  local name=$1 want=$2 got=0
  "$hook" >/dev/null 2>&1 || got=$?
  if [ "$got" -eq "$want" ]; then
    pass=$((pass + 1)); echo "ok   $name"
  else
    fail=$((fail + 1)); echo "FAIL $name (exit $got, want $want)"
  fi
  reset_index
}

reset_index

aws_secret=$(printf 'wJalrXUtnFEMI/K7MDENG/bPxRfiCYEXAMPLEKEY')
gh_token="ghp_$(printf 'A%.0s' {1..36})"
pem_header="-----BEGIN ""RSA PRIVATE KEY-----"
long_pass=$(printf 'h%.0s' {1..24})
db_url="postgres"; db_url="$db_url://user:password@localhost:5432/app"

stage "notes.txt" "hello world"
check "clean file" 0

stage "secrets.toml" "hello"
check "secret filename" 1

stage "deploy.sh" "aws_secret_access_key=$aws_secret"
check "aws secret key" 1

stage "ci.yml" "token: $gh_token"
check "github token" 1

stage "db.yml" "DB_PASSWORD=$long_pass"
check "unquoted password" 1

stage "key.txt" "$pem_header"
check "private key header" 1

stage ".env" "hello"
check "force-added untracked .env" 1

stage ".env.example" "DATABASE_URL=$db_url"
check "example env placeholder" 0

stage ".env.example" "GITHUB_TOKEN=$gh_token"
check "example env real token" 1

# --tracked mode (the CI backstop): a throwaway repo, no hooks involved.
unset GIT_INDEX_FILE
tracked="$tmp/tracked-repo"
git init -q "$tracked"
git -C "$tracked" config user.email test@example.com
git -C "$tracked" config user.name test
printf 'clean\n' > "$tracked/a.txt"
git -C "$tracked" add a.txt
git -C "$tracked" commit -qm clean

tracked_check() { # <name> <expected-exit>
  local name=$1 want=$2 got=0
  (cd "$tracked" && bash "$root/scripts/secret-scan.sh" --tracked) >/dev/null 2>&1 || got=$?
  if [ "$got" -eq "$want" ]; then
    pass=$((pass + 1)); echo "ok   $name"
  else
    fail=$((fail + 1)); echo "FAIL $name (exit $got, want $want)"
  fi
}

tracked_check "tracked clean tree" 0

printf 'token: %s\n' "$gh_token" > "$tracked/b.txt"
git -C "$tracked" add b.txt
git -C "$tracked" commit -qm secret
tracked_check "tracked secret" 1

echo
echo "passed $pass, failed $fail"
[ "$fail" -eq 0 ]
