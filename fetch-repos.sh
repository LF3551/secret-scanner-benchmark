#!/usr/bin/env bash
# Clones the test projects and pins each one to the commit in config.json.
set -euo pipefail
cd "$(dirname "$0")"; mkdir -p repos
python3 -c 'import json; [print(n, r["url"], r["commit"]) for n, r in json.load(open("config.json"))["repos"].items()]' |
while read -r name url commit; do
  [ -d "repos/$name" ] || git clone -q --single-branch --no-tags "$url" "repos/$name"
  git -C "repos/$name" reset -q --hard "$commit"
done
