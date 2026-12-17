# Secret scanner benchmark: Gitleaks, Betterleaks, TruffleHog

Plants fake credentials in throwaway Git repositories and counts what each scanner finds. Also measures scan time, memory and the number of findings on three public projects.

Results and discussion:
- EN: [Gitleaks vs Betterleaks vs TruffleHog](https://www.alekseialeinikov.com/en/blog/topics/security/gitleaks-vs-betterleaks-vs-trufflehog)
- DE: [Gitleaks vs. Betterleaks vs. TruffleHog im Vergleich](https://www.alekseialeinikov.com/de/blog/topics/security/gitleaks-vs-betterleaks-vs-trufflehog-vergleich)

**Every credential is random and was never issued by a provider.** Values are created at runtime, so no token is stored in this repository. All scans run without network access.

## Run

You need Docker and Git.

```bash
docker build -t secret-bench .

# 1. Detection: 840 planted secrets and 300 look-alikes (three seeds)
docker run --rm --network none -v "$PWD":/work:ro secret-bench python3 detect.py

# 2. Moving a Gitleaks setup to Betterleaks v2
docker run --rm --network none -v "$PWD":/work:ro secret-bench bash /work/migration/check.sh

# 3. Speed and noise on Flask, Prometheus and Django (about 500 MB to clone)
./fetch-repos.sh
docker run --rm --network none -v "$PWD":/work:ro -v "$PWD/repos":/repos:ro secret-bench \
  python3 speed.py /repos/flask /repos/prometheus /repos/django
```

The Docker image downloads the official release archives and checks them against the published checksums. Versions are pinned in the `Dockerfile`, the project commits in `config.json`.

## Good to know

- Scanners run with default settings. The "everything on" columns add merge commits, commit messages and archives where a tool supports them.
- TruffleHog runs with `--no-verification`, because fake keys cannot be verified. Its main strength, checking whether a key still works, is therefore not measured.
- `speed.py` prints counts only, never a finding.
- A look-alike counts as a false alarm when a scanner reports anything in its file.
