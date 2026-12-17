FROM debian:13-slim
RUN apt-get update -qq && apt-get install -y -qq --no-install-recommends git time ca-certificates curl python3 openssl >/dev/null && rm -rf /var/lib/apt/lists/*
ARG GITLEAKS=8.30.1 BETTERLEAKS=2.0.3 TRUFFLEHOG=3.100.1 TARGETARCH
# Official release archives only; every archive is checked against the published checksums.
RUN set -eu; mkdir /dl; cd /dl; \
  A=$TARGETARCH; X=$([ "$A" = amd64 ] && echo x64 || echo arm64); \
  get(){ curl -fsSLO "https://github.com/$1/releases/download/v$2/$3"; }; \
  get gitleaks/gitleaks $GITLEAKS gitleaks_${GITLEAKS}_linux_$X.tar.gz; get gitleaks/gitleaks $GITLEAKS gitleaks_${GITLEAKS}_checksums.txt; \
  get betterleaks/betterleaks $BETTERLEAKS betterleaks_${BETTERLEAKS}_linux_$X.tar.gz; get betterleaks/betterleaks $BETTERLEAKS checksums.txt; \
  get trufflesecurity/trufflehog $TRUFFLEHOG trufflehog_${TRUFFLEHOG}_linux_$A.tar.gz; get trufflesecurity/trufflehog $TRUFFLEHOG trufflehog_${TRUFFLEHOG}_checksums.txt; \
  cat *checksums.txt | sha256sum -c --ignore-missing; \
  for t in gitleaks betterleaks trufflehog; do tar xzf ${t}_*.tar.gz -C /usr/local/bin $t; done; rm -rf /dl
RUN useradd -m bench && git config --system --add safe.directory '*'
USER bench
WORKDIR /work
