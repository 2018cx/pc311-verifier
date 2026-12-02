#!/bin/sh
set -eu
cd "$(dirname "$0")"
python3 -m unittest discover -s . -v
run() {
  expected="$1"; shift
  rc=0
  python3 verify.py "$@" || rc="$?"
  printf 'exit=%s expected=%s\n' "$rc" "$expected"
  test "$rc" = "$expected"
}
run 0 chsh_quantum.json chsh_gram.json
run 0 chsh_upper.json chsh_dual.json
run 0 pr_exclusion.json chsh_dual.json
run 1 pr_membership_false.json pr_forged_gram.json
run 1 chsh_upper.json chsh_bad_dual.json
