#!/usr/bin/env python3
"""Runs the three scanners on the planted repository and scores them. Offline by design."""
import collections, json, os, shutil, subprocess, sys

T = "/tmp/b"
RUNS = {
    "Gitleaks": "gitleaks git {r} --no-banner -l error -f json -r {o} --exit-code 0",
    "Betterleaks": "betterleaks git {r} -s --no-banner --validate=false --analyze=false -o {o}.jsonl --exit-code=0",
    "TruffleHog": "trufflehog git file://{r} --no-verification --no-update --json > {o}",
    "Gitleaks, everything on": "gitleaks git {r} --no-banner -l error --max-archive-depth 8 --log-opts='--all -m' -f json -r {o} --exit-code 0",
    "Betterleaks, everything on": "betterleaks git {r} -s --no-banner --validate=false --analyze=false --include=merges,commit-messages -o {o}.jsonl --exit-code=0",
}


def load(tool, o):
    """-> list of (secret text, rule)"""
    if tool.startswith("Gitleaks"):
        return [(x["Secret"], x["RuleID"], x["File"]) for x in json.load(open(o))]
    res = []
    for l in open(o + (".jsonl" if tool.startswith("Better") else "")):
        l = l.strip()
        if not l: continue
        x = json.loads(l)
        if tool.startswith("Better"):
            f = x.get("finding")
            if f: res.append((f["match"].get("value") or f["match"]["full"], f["rule_id"], f["location"].get("path", "")))
        elif "DetectorName" in x:
            g = x["SourceMetadata"]["Data"]["Git"]
            res.append((x["Raw"] + "\n" + x.get("RawV2", ""), x["DetectorName"], g.get("file", "")))
    return res


norm = lambda s: s.replace("\\n", "\n").replace("\n", "").replace(" ", "")
hit = lambda truth, found: truth in found or (len(found) >= 12 and found in truth)
total = collections.Counter(); got = collections.defaultdict(collections.Counter); noise = collections.defaultdict(collections.Counter)
for seed in (1, 2, 3):
    shutil.rmtree(T, ignore_errors=True); os.makedirs(T)
    subprocess.run([sys.executable, "/work/generate.py", T + "/repo", str(seed), T + "/truth.json"], check=True)
    truth = json.load(open(T + "/truth.json"))
    for t in truth: total[t["group"], t["kind"]] += 1
    for tool, cmd in RUNS.items():
        o = f"{T}/out"; [os.remove(p) for p in (o, o + ".jsonl") if os.path.exists(p)]
        p = subprocess.run(cmd.format(r=T + "/repo", o=o), shell=True, capture_output=True, text=True)
        if p.returncode: print("!!", tool, p.returncode, p.stderr[-600:])
        found = load(tool, o); texts = [(norm(s), rule, f) for s, rule, f in found]
        if seed == 1 and "-v" in sys.argv: print(tool, len(found), collections.Counter(x[1] for x in found).most_common(40))
        for t in truth:
            v = norm(t["value"])
            ok = any(hit(v, s) for s, _, _ in texts)
            if t["group"] == "decoy":  # a look-alike counts when anything is reported in its file
                ok = any(t["path"] in f for _, _, f in texts)
            got[tool][t["group"], t["kind"]] += ok
names = list(RUNS)
for g in ("provider", "generic", "decoy", "place"):
    print("\n##", g); print("kind | of | " + " | ".join(names))
    s = collections.Counter()
    for (gg, k), n in total.items():
        if gg == g:
            print(k, "|", n, "|", " | ".join(str(got[x][g, k]) for x in names)); s["n"] += n
            for x in names: s[x] += got[x][g, k]
    print("TOTAL |", s["n"], "|", " | ".join(str(s[x]) for x in names))
