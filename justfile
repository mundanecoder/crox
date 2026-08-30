set shell := ["zsh", "-cu"]

default:
    just --list

setup:
    pnpm install
    cd backend && uv sync --extra dev

web:
    pnpm dev:web

api:
    cd backend && uv run uvicorn crox.main:app --reload --host 127.0.0.1 --port 8000

test-api:
    cd backend && uv run python -m unittest discover -s tests

test-web-auth:
    pnpm test:web-auth

db-check:
    cd backend && uv run python -m crox.core.db_tools check

db-init:
    cd backend && uv run python -m crox.core.db_tools init

db-current:
    cd backend && uv run python -m crox.core.db_tools current

db-stamp-head:
    cd backend && uv run python -m crox.core.db_tools stamp-head

storage-check:
    cd backend && uv run python -m crox.core.storage_tools

check-api:
    cd backend && uv run python -m compileall crox tests
    cd backend && uv run python -m unittest discover -s tests

typecheck:
    pnpm typecheck

lint:
    pnpm lint

build:
    pnpm build

check:
    just check-api
    just test-web-auth
    just typecheck
    just lint
    just build
