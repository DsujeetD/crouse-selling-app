#!/usr/bin/env bash
set -e
cd "$(dirname "$0")"

if ! docker compose version >/dev/null 2>&1; then
  echo "Docker Desktop is required. Install it from https://docker.com/products/docker-desktop"
  exit 1
fi

docker compose up --build