#!/usr/bin/env bash
# Runs on the VPS (called by the GitHub deploy job, or by hand):
# rebuild the container, wait for it to report healthy, roll back if it does not.
set -euo pipefail
cd "$(dirname "$0")/.."

image=subscriber-role-bot
if docker image inspect "$image" >/dev/null 2>&1; then
  docker tag "$image" "$image:previous"
fi

docker compose up -d --build

for _ in $(seq 30); do
  status=$(docker inspect --format '{{.State.Health.Status}}' "$(docker compose ps -q bot)")
  if [ "$status" = healthy ]; then
    echo "deployed $(git rev-parse --short HEAD)"
    docker image prune -f >/dev/null
    exit 0
  fi
  [ "$status" = unhealthy ] && break
  sleep 5
done

echo "bot did not become healthy, rolling back"
docker compose logs --tail=50 bot || true
if docker image inspect "$image:previous" >/dev/null 2>&1; then
  docker tag "$image:previous" "$image"
  docker compose up -d --no-build
fi
exit 1
