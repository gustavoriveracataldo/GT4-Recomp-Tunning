FROM registry.gitlab.steamos.cloud/proton/steamrt4/sdk/x86_64:4.0.20260714.251823-0@sha256:6c1789cad862fd8ed9d46d71bbf8752bb7cb2336ab5e9680c0f0e3e7c88d77f1
USER 0
RUN sed -i 's|http://deb.debian.org|https://deb.debian.org|g' /etc/apt/sources.list && \
    apt-get update && apt-get install -y --no-install-recommends \
    libgtk-3-dev libwebkit2gtk-4.1-dev libayatana-appindicator3-dev librsvg2-dev \
    && rm -rf /var/lib/apt/lists/*
RUN curl --fail --location --retry 3 -o /tmp/rust.tar.xz \
      https://static.rust-lang.org/dist/rust-1.92.0-x86_64-unknown-linux-gnu.tar.xz && \
    echo 'd2ccef59dd9f7439f2c694948069f789a044dc1addcc0803613232af8f88ee0c  /tmp/rust.tar.xz' | sha256sum --check && \
    tar -xJf /tmp/rust.tar.xz -C /tmp && \
    /tmp/rust-1.92.0-x86_64-unknown-linux-gnu/install.sh --prefix=/opt/rust \
      --components=rustc,cargo,rust-std-x86_64-unknown-linux-gnu --disable-ldconfig && \
    rm -rf /tmp/rust.tar.xz /tmp/rust-1.92.0-x86_64-unknown-linux-gnu
ENV PATH=/opt/rust/bin:$PATH
