#!/usr/bin/env python3
"""Builds a throwaway Git repository with planted FAKE credentials and harmless look-alikes.

Every value is random and was never issued by a provider. Prefixes are joined at runtime,
so this source file itself contains no token-shaped string.
"""
import base64, hashlib, json, os, random, string, subprocess, sys, uuid, zipfile, zlib

out, seed = sys.argv[1], int(sys.argv[2])
R = random.Random(seed)
AN = string.ascii_letters + string.digits
B62 = string.digits + string.ascii_uppercase + string.ascii_lowercase
HEX = "0123456789abcdef"
N = 10
r = lambda n, a=AN: "".join(R.choice(a) for _ in range(n))
b64 = lambda n: base64.b64encode(R.randbytes(n)).decode()
url64 = lambda b: base64.urlsafe_b64encode(b).decode().rstrip("=")
P = lambda *x: "".join(x)


def crc62(body):  # GitHub and npm end their tokens with a base62 CRC32 checksum
    n, s = zlib.crc32(body.encode()), ""
    while n:
        n, d = divmod(n, 62)
        s = B62[d] + s
    return body + s.rjust(6, "0")


def jwt():
    h = url64(b'{"alg":"HS256","typ":"JWT"}')
    p = url64(json.dumps({"sub": r(12), "iat": R.randrange(10**9, 2 * 10**9)}).encode())
    return f"{h}.{p}.{url64(R.randbytes(32))}"


def pem():  # a real, freshly generated RSA key: some scanners parse the key before reporting it
    return subprocess.run(["openssl", "genrsa", "-traditional", "2048"], check=True, capture_output=True, text=True).stdout.strip()


PROVIDER = {
    "GitHub PAT": ("GITHUB_TOKEN", lambda: P("gh", "p_") + crc62(r(30))),
    "AWS access key": ("AWS", lambda: P("AK", "IA") + r(16, string.ascii_uppercase + "234567")),
    "Stripe live key": ("STRIPE_SECRET_KEY", lambda: P("sk_", "live_51") + r(97)),
    "Slack bot token": ("SLACK_BOT_TOKEN", lambda: P("xo", "xb-") + f"{r(12,'123456789')}-{r(13,'123456789')}-{r(24)}"),
    "GitLab PAT": ("GITLAB_TOKEN", lambda: P("gl", "pat-") + r(20)),
    "OpenAI key": ("OPENAI_API_KEY", lambda: P("sk-", "proj-") + r(74) + P("T3Blbk", "FJ") + r(74)),
    "Anthropic key": ("ANTHROPIC_API_KEY", lambda: P("sk-", "ant-api03-") + r(93) + "AA"),
    "SendGrid key": ("SENDGRID_API_KEY", lambda: P("S", "G.") + r(22) + "." + r(43)),
    "npm token": ("NPM_TOKEN", lambda: P("np", "m_") + crc62(r(30))),
    "Google API key": ("GOOGLE_API_KEY", lambda: P("AI", "zaSy") + r(33)),
    "Hugging Face token": ("HF_TOKEN", lambda: P("h", "f_") + r(34, string.ascii_letters)),
    "DigitalOcean token": ("DIGITALOCEAN_TOKEN", lambda: P("dop", "_v1_") + r(64, HEX)),
    "Shopify token": ("SHOPIFY_ACCESS_TOKEN", lambda: P("sh", "pat_") + r(32, HEX)),
}
GENERIC = {
    "Private key (PEM)": (None, pem),
    "Database URL": ("DATABASE_URL", lambda: r(20)),
    "JWT": ("SERVICE_JWT", jwt),
    "Password variable": ("DB_PASSWORD", lambda: r(20, AN + "!#%*+-_")),
    "Internal API key": ("BILLING_API_KEY", lambda: r(40, HEX)),
}
DECOY = {
    "Placeholder": lambda: ("API_KEY", R.choice(["your-api-key-here", "changeme", "<insert-token>", "xxxxxxxxxxxxxxxxxxxx", "replace_me_before_deploy"])),
    "Environment reference": lambda: ("STRIPE_SECRET_KEY", "${STRIPE_SECRET_KEY}"),
    "UUID": lambda: ("TENANT_ID", str(uuid.UUID(int=R.getrandbits(128), version=4))),
    "Git commit SHA": lambda: ("BUILD_COMMIT", r(40, HEX)),
    "Image digest": lambda: ("API_IMAGE", "registry.internal/api@sha256:" + r(64, HEX)),
    "Lockfile integrity": lambda: ("integrity", "sha512-" + b64(64)),
    "AWS docs sample key": lambda: ("AWS_ACCESS_KEY_ID", P("AK", "IA", "IOSFODNN7", "EXAMPLE")),
    "Stripe publishable key": lambda: ("STRIPE_PUBLISHABLE_KEY", P("pk_", "live_51") + r(97)),
    "SSH public key": lambda: ("DEPLOY_PUBLIC_KEY", "ssh-ed25519 AAAAC3NzaC1lZDI1NTE5AAAAI" + b64(33)[:43]),
    "SOPS-encrypted value": lambda: ("db_password", f"ENC[AES256_GCM,data:{b64(15)},iv:{b64(32)},tag:{b64(16)},type:str]"),
}
truth, tick = [], [1_700_000_000]


def git(*a, **k):
    tick[0] += 60
    env = {**os.environ, "GIT_AUTHOR_DATE": f"{tick[0]} +0000", "GIT_COMMITTER_DATE": f"{tick[0]} +0000"}
    return subprocess.run(["git", "-C", out, "-c", "user.name=dev", "-c", "user.email=dev@corp.internal",
                           "-c", "commit.gpgsign=false", *a], check=k.get("check", True), env=env, capture_output=True, text=True)


def write(path, text):
    p = os.path.join(out, path)
    os.makedirs(os.path.dirname(p), exist_ok=True)
    open(p, "w").write(text)


def line(kind, name, v, i):
    """Same four file styles for secrets and look-alikes."""
    if kind == "AWS access key":
        s = b64(30)
        return [("env", f"AWS_ACCESS_KEY_ID={v}\nAWS_SECRET_ACCESS_KEY={s}\n"),
                ("py", f'aws_access_key_id = "{v}"\naws_secret_access_key = "{s}"\n'),
                ("yaml", f"aws_access_key_id: {v}\naws_secret_access_key: {s}\n"),
                ("json", json.dumps({"aws_access_key_id": v, "aws_secret_access_key": s}, indent=2) + "\n")][i % 4]
    if name is None:
        return "pem", v + "\n"
    if kind == "Database URL":
        v = f"postgres://orders:{v}@db.corp.internal:5432/orders"
    if kind == "Shopify token":  # the token is useless without its store, so real configs carry both
        d = f"{r(10, string.ascii_lowercase)}.myshopify.com"
        return [("env", f"SHOPIFY_STORE={d}\n{name}={v}\n"), ("py", f'SHOPIFY_STORE = "{d}"\n{name} = "{v}"\n'),
                ("yaml", f'shopify_store: "{d}"\n{name.lower()}: "{v}"\n'),
                ("json", json.dumps({"shopify_store": d, name.lower(): v}, indent=2) + "\n")][i % 4]
    return [("env", f"{name}={v}\n"), ("py", f'{name} = "{v}"\n'), ("yaml", f'{name.lower()}: "{v}"\n'),
            ("json", json.dumps({name.lower(): v}, indent=2) + "\n")][i % 4]


def put(group, kind, value, path):
    truth.append({"group": group, "kind": kind, "value": value, "path": path})


os.makedirs(out)
git("init", "-q", "-b", "main")
write("README.md", "# orders service\n")
n = 0
for group, table in (("provider", PROVIDER), ("generic", GENERIC)):
    for kind, (name, make) in table.items():
        for i in range(N):
            v = make(); ext, text = line(kind, name, v, i); n += 1
            path = f"services/s{n:03d}/settings.{ext}"; write(path, text); put(group, kind, v, path)
for kind, make in DECOY.items():
    for i in range(N):
        name, v = make(); ext, text = line(kind, name, v, i); n += 1
        path = f"services/s{n:03d}/settings.{ext}"; write(path, text); put("decoy", kind, v, path)
git("add", "-A"); git("commit", "-qm", "add services")

# Where the secret hides: four token types, five of each, per place.
TOK = ["GitHub PAT", "Stripe live key", "Slack bot token", "GitLab PAT"]
def batch(place):
    for k in TOK:
        for i in range(5):
            yield k, PROVIDER[k][0], PROVIDER[k][1](), f"{place}/{k.split()[0].lower()}{i}"

rows = list(batch("removed"))
for k, name, v, p in rows: write(p + ".env", f"{name}={v}\n"); put("place", "Deleted in a later commit", v, p + ".env")
git("add", "-A"); git("commit", "-qm", "wip"); git("rm", "-rq", "removed"); git("commit", "-qm", "cleanup")
for k, name, v, p in batch("k8s"):
    write(p + ".yaml", f"apiVersion: v1\nkind: Secret\nmetadata:\n  name: app\ndata:\n  {name}: {base64.b64encode(v.encode()).decode()}\n")
    put("place", "Base64 in a Kubernetes Secret", v, p + ".yaml")
for k, name, v, p in batch("backup"):
    os.makedirs(f"{out}/backup", exist_ok=True)
    with zipfile.ZipFile(f"{out}/{p}.zip", "w", zipfile.ZIP_DEFLATED) as z: z.writestr("settings.env", f"{name}={v}\n")
    put("place", "Inside a committed ZIP", v, p + ".zip")
git("add", "-A"); git("commit", "-qm", "manifests and backups")
for k, name, v, p in batch("message"):
    write(p + ".txt", "deploy\n"); git("add", "-A"); git("commit", "-qm", f"deploy with {name}={v}")
    put("place", "Commit message", v, p)
git("checkout", "-qb", "feature"); write("feature.txt", "feature\n"); git("add", "-A"); git("commit", "-qm", "feature")
git("checkout", "-q", "main"); write("main.txt", "main\n"); git("add", "-A"); git("commit", "-qm", "main")
git("merge", "-q", "--no-commit", "--no-ff", "feature")
for k, name, v, p in batch("merge"):
    write(p + ".env", f"{name}={v}\n"); put("place", "Added only in a merge commit", v, p + ".env")
git("add", "-A"); git("commit", "-qm", "merge feature")
assert len({t["value"] for t in truth if t["group"] != "decoy"}) == sum(t["group"] != "decoy" for t in truth)
json.dump(truth, open(sys.argv[3], "w"))
