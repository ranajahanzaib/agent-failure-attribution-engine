.PHONY: setup dev api analyze demo validate taxonomy test test-web
setup:
	uv sync --locked
	pnpm install --frozen-lockfile

dev:
	uv run cascade serve --host 127.0.0.1 --port 8000 & \
	api_pid=$$!; \
	trap 'kill $$api_pid' EXIT INT TERM; \
	until curl --silent --fail http://127.0.0.1:8000/health >/dev/null; do sleep 1; done; \
	pnpm --filter @cascade/web dev

api:
	uv run cascade serve --host 127.0.0.1 --port 8000

analyze:
	uv run cascade analyze $(TRACE)

demo:
	uv run cascade analyze fixtures/failed-runs/research-handoff.jsonl --markdown

validate:
	uv run cascade validate $(TRACE)

taxonomy:
	uv run cascade taxonomy

test:
	uv run python -m unittest discover -s tests -v

test-web:
	pnpm --filter @cascade/web build
	pnpm --filter @cascade/web test:e2e
