# Linux-only carrier build and unit tests, with the system WebKitGTK.
FROM rust:bookworm@sha256:ee8a3230f0354f37138a93947f3e75893448215e160623e125340aa2da114b1d AS build
RUN apt-get update && apt-get install -y --no-install-recommends \
    libwebkit2gtk-4.1-dev libgtk-3-dev libayatana-appindicator3-dev \
    librsvg2-dev pkg-config build-essential && rm -rf /var/lib/apt/lists/*
WORKDIR /src
COPY Cargo.toml Cargo.lock build.rs tauri.conf.json ./
COPY src src
COPY icons icons
COPY ui ui
ENV CARGO_BUILD_JOBS=2
RUN cargo test --locked --all-targets
RUN cargo build --locked --release && mkdir /out && cp target/release/dsh-desktop-tauri /out/
FROM scratch AS artifact
COPY --from=build /out/ /
