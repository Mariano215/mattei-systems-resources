# Rattle runs only on x86-64 Linux. On Apple silicon this image is emulated, so don't time programs there.
FROM --platform=linux/amd64 ubuntu:24.04

RUN apt-get update && apt-get install -y --no-install-recommends \
        build-essential ca-certificates curl file git less procps python3 unzip xz-utils \
    && rm -rf /var/lib/apt/lists/*

# Bazel, as Rattle's .bazelversion wants it, from GitHub's release
RUN curl -fsSL -o /usr/local/bin/bazel \
        https://github.com/bazelbuild/bazel/releases/download/9.3.1/bazel-9.3.1-linux-x86_64 \
    && echo "7f775b54bbec487efaf0f49ccda1d2ed02cd34f582edfdd6aeeec76e39ef585c  /usr/local/bin/bazel" | sha256sum --check \
    && chmod +x /usr/local/bin/bazel

# AnTT's folder names its own nightly, which rustup fetches on first use
RUN curl -fsSL https://sh.rustup.rs | sh -s -- -y --profile minimal --default-toolchain none
ENV PATH=/root/.cargo/bin:$PATH

# The source and the build live in the volume `rattle-work`, so they outlast the container.
WORKDIR /work
