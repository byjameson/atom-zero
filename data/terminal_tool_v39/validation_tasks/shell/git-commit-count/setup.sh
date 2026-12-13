#!/usr/bin/env bash
set -eu
rm -rf .git
git init -q
git config user.email "eval@example.com"
git config user.name "Eval"
for name in one two three; do
  printf '%s\n' "$name" >> events.txt
  git add events.txt
  git commit -qm "$name"
done
