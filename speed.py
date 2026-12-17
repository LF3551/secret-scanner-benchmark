#!/usr/bin/env python3
"""Full-history scan: one warm-up, then the median of three runs. Prints counts only, never a finding."""
import collections, json, os, statistics, subprocess, sys
CMD = {
    "Gitleaks": "gitleaks git {r} --no-banner -l error -f json -r /tmp/o.json --exit-code 0",
    "Betterleaks": "betterleaks git {r} -s --no-banner --validate=false --analyze=false -o /tmp/o.json --exit-code=0",
    "TruffleHog": "trufflehog git file://{r} --no-verification --no-update --json > /tmp/o.json",
}
for repo in sys.argv[1:]:
    for tool, c in CMD.items():
        t, m = [], []
        for i in range(4):
            if os.path.exists("/tmp/o.json"): os.remove("/tmp/o.json")
            p = subprocess.run(["/usr/bin/time", "-f", "@%e %M", "sh", "-c", c.format(r=repo)], capture_output=True, text=True)
            if p.returncode: print("!!", tool, p.stderr[-400:])
            e, k = p.stderr.rsplit("@", 1)[1].split()
            if i: t.append(float(e)); m.append(int(k) / 1024)
        raw = open("/tmp/o.json").read()
        if tool == "Gitleaks": f = [(x["RuleID"], x["File"], x["Secret"]) for x in json.loads(raw)]
        elif tool == "Betterleaks": f = [(x["rule_id"], x["location"].get("path", ""), x["match"].get("value", "")) for x in json.loads(raw)["findings"]]
        else: f = [(x["DetectorName"], x["SourceMetadata"]["Data"]["Git"].get("file", ""), x["Raw"]) for x in map(json.loads, filter(None, raw.splitlines())) if "DetectorName" in x]
        test = sum("test" in x[1].lower() or "docs" in x[1].lower() or "example" in x[1].lower() for x in f)
        print(f"{os.path.basename(repo)} | {tool} | {statistics.median(t):.2f}s {t} | {max(m):.0f} MB | findings {len(f)}, distinct {len({x[2] for x in f})}, in tests/docs/examples {test} | {collections.Counter(x[0] for x in f).most_common(6)}", flush=True)
