# antlion sandbox: one image for the agent container and the grader container.
# Python 3.12 + pytest, Node 22 (node:test), Go 1.25, Rust stable + cargo-nextest, lizard. No network at run time.
FROM node:22-bookworm-slim AS node
FROM golang:1.25-bookworm AS go
FROM rust:1-slim-bookworm AS rust
RUN curl -LsSf https://get.nexte.st/latest/linux 2>/dev/null | tar zxf - -C /usr/local/cargo/bin \
    || (apt-get update && apt-get install -y --no-install-recommends curl ca-certificates \
        && curl -LsSf https://get.nexte.st/latest/linux | tar zxf - -C /usr/local/cargo/bin)

FROM python:3.12-slim-bookworm
RUN apt-get update && apt-get install -y --no-install-recommends gcc libc6-dev git ca-certificates \
    && rm -rf /var/lib/apt/lists/*
COPY --from=node /usr/local/bin/node /usr/local/bin/node
COPY --from=go /usr/local/go /usr/local/go
COPY --from=rust /usr/local/cargo /usr/local/cargo
COPY --from=rust /usr/local/rustup /usr/local/rustup
RUN pip install --no-cache-dir pytest==8.3.4 lizard==1.17.13

ENV RUSTUP_HOME=/usr/local/rustup CARGO_HOME=/usr/local/cargo CARGO_NET_OFFLINE=true \
    GOTOOLCHAIN=local GOFLAGS=-mod=mod GOPROXY=off CGO_ENABLED=0 GOTELEMETRY=off \
    PATH=/usr/local/cargo/bin:/usr/local/go/bin:$PATH \
    PYTHONDONTWRITEBYTECODE=1 PIP_NO_INDEX=1

RUN useradd -m -u 10001 runner && mkdir -p /workspace /grade && chown runner:runner /workspace /grade \
    && chmod -R a+rX /usr/local/cargo /usr/local/rustup
USER runner
ENV GOCACHE=/home/runner/.cache/go-build CARGO_TARGET_DIR=/home/runner/target
# warm the Go std build cache and Rust's std so the first grade doesn't pay for it
RUN go build std && cd /tmp && cargo new --lib warm -q && cd warm && cargo test -q && cd / && rm -rf /tmp/warm \
    && node --version && go version && rustc --version && cargo nextest --version && python -m pytest --version
WORKDIR /workspace
CMD ["tail", "-f", "/dev/null"]
