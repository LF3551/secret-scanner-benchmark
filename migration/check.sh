#!/bin/bash
# Does a Gitleaks setup survive the move to Betterleaks v2? All tokens are random and fake.
T=$(mktemp -d); cd $T; git init -q .; mkdir fixtures app
rnd() { head -c 4000 /dev/urandom | tr -dc 'a-z0-9' | head -c 32; }
echo "TOKEN=svc_$(rnd)" > fixtures/a.env; echo "TOKEN=svc_$(rnd)" > app/b.env
git add -A; git -c user.name=d -c user.email=d@d.d commit -qm x
echo "--- Gitleaks, own config";          gitleaks git . -c /work/migration/gitleaks.toml --no-banner 2>&1 | tail -2
echo "--- Betterleaks v2, Gitleaks config"; betterleaks git . -c /work/migration/gitleaks.toml --no-banner 2>&1 | tail -8; 
echo "--- Betterleaks v2, translated";    betterleaks config check --config /work/migration/betterleaks.toml 2>&1 | tail -3; betterleaks git . -c /work/migration/betterleaks.toml --no-banner --redact 2>&1 | tail -12; echo
echo "--- .gitleaks.toml in the repo root, no -c"; cp /work/migration/gitleaks.toml .gitleaks.toml; 
gitleaks git . --no-banner 2>&1 | tail -1; betterleaks git . --no-banner 2>&1 | tail -2
echo "--- old CI flags"
for a in "detect --source ." "git . --report-format sarif --report-path r.sarif" "git . --baseline-path b.json" "git --staged ." "git . --log-opts=--all"; do echo "\$ betterleaks $a"; betterleaks $a --no-banner 2>&1 | tail -1; echo "exit ${PIPESTATUS[0]}"; done
echo "--- -v"; P=gh; echo "T=${P}p_$(head -c 4000 /dev/urandom | tr -dc 'A-Za-z0-9' | head -c 36)" > app/c.env
betterleaks fs app/c.env --no-banner --redact 2>&1 | tail -12;  betterleaks fs app/c.env -v --provider-debug --no-banner --redact 2>&1 | tail -25
echo "--- gitleaks:allow"; sed 's/$/ # gitleaks:allow/' app/c.env > app/d.env; betterleaks fs app/d.env --no-banner 2>&1 | tail -1
echo "--- staged diff"; git add app/c.env; git diff --cached --no-ext-diff --no-textconv --no-color --src-prefix=a/ --dst-prefix=b/ | betterleaks stdin --git-diff --redact --no-banner 2>&1 | tail -3
