FROM rust:1.99-bookworm AS builder
WORKDIR /source
COPY Cargo.toml Cargo.lock ./
COPY crates crates
COPY services/trace-api services/trace-api
COPY migrations migrations
RUN cargo build --release -p trace-api

FROM debian:bookworm-slim
RUN apt-get update && apt-get install -y --no-install-recommends ca-certificates && rm -rf /var/lib/apt/lists/*
COPY --from=builder /source/target/release/trace-api /usr/local/bin/trace-api
ENV TRACE_API_BIND=0.0.0.0:8080
EXPOSE 8080
ENTRYPOINT ["trace-api"]
