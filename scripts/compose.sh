#!/bin/sh
set -eu

ROOT_DIR="$(CDPATH= cd -- "$(dirname -- "$0")/.." && pwd)"
PROJECT_PREFIX="hwim"
DEFAULT_STACK="docker-compose.yml"
DEV_STACK="docker-compose.dev.yml"
CLUSTER_STACK="docker-compose.cluster.yml"
STACK_FILE="$DEFAULT_STACK"
PYTHON_BASE_IMAGE="${IM_PYTHON_BASE_IMAGE:-docker.m.daocloud.io/library/python:3.12-slim}"
NODE_BASE_IMAGE="${IM_NODE_BASE_IMAGE:-docker.m.daocloud.io/library/node:20}"
MYSQL_IMAGE="${IM_MYSQL_IMAGE:-docker.m.daocloud.io/library/mysql:8.0}"
REDIS_IMAGE="${IM_REDIS_IMAGE:-docker.m.daocloud.io/library/redis:7-alpine}"
NGINX_IMAGE="${IM_NGINX_IMAGE:-docker.m.daocloud.io/library/nginx:1.27-alpine}"

die() {
  echo "$*" >&2
  exit 1
}

have_command() {
  command -v "$1" >/dev/null 2>&1
}

docker_access_check() {
  if docker info >/dev/null 2>"$ROOT_DIR/.docker_access_err"; then
    rm -f "$ROOT_DIR/.docker_access_err"
    return 0
  fi
  ERR_MSG="$(cat "$ROOT_DIR/.docker_access_err" 2>/dev/null || true)"
  rm -f "$ROOT_DIR/.docker_access_err"
  case "$ERR_MSG" in
    *"permission denied while trying to connect to the Docker daemon socket"*)
      die "Docker is installed, but your current user cannot access the Docker daemon. Fix by using a user in the docker group, or run with sudo if your environment requires it."
      ;;
    *)
      die "Docker is installed, but the daemon is unavailable: $ERR_MSG"
      ;;
  esac
}

container_name() {
  echo "${PROJECT_PREFIX}_$1"
}

volume_name() {
  echo "${PROJECT_PREFIX}_$1"
}

network_name() {
  echo "${PROJECT_PREFIX}_net"
}

remove_container_if_exists() {
  NAME="$1"
  if docker ps -a --format '{{.Names}}' | grep -qx "$NAME"; then
    docker rm -f "$NAME" >/dev/null
  fi
}

ensure_volume() {
  docker volume inspect "$1" >/dev/null 2>&1 || docker volume create "$1" >/dev/null
}

ensure_network() {
  docker network inspect "$1" >/dev/null 2>&1 || docker network create "$1" >/dev/null
}

wait_for_health() {
  NAME="$1"
  ATTEMPTS=0
  while [ "$ATTEMPTS" -lt 60 ]; do
    STATUS="$(docker inspect --format '{{if .State.Health}}{{.State.Health.Status}}{{else}}{{.State.Status}}{{end}}' "$NAME" 2>/dev/null || true)"
    if [ "$STATUS" = "healthy" ] || [ "$STATUS" = "running" ]; then
      return 0
    fi
    ATTEMPTS=$((ATTEMPTS + 1))
    sleep 2
  done
  die "Container '$NAME' did not become healthy in time."
}

build_single_stack_images() {
  docker build \
    -t "${PROJECT_PREFIX}-backend:local" \
    --build-arg PYTHON_BASE_IMAGE="$PYTHON_BASE_IMAGE" \
    "$ROOT_DIR/im-backend/im-backend"
  docker build \
    -t "${PROJECT_PREFIX}-frontend:local" \
    --build-arg NODE_BASE_IMAGE="$NODE_BASE_IMAGE" \
    --build-arg NEXT_PUBLIC_BACKEND_URL="http://backend:8000/" \
    --build-arg NEXT_PUBLIC_WEBSOCKET_URL="ws://backend:8000/ws" \
    --build-arg NEXT_PUBLIC_BROWSER_BACKEND_URL="http://localhost:8000" \
    "$ROOT_DIR/im-frontend"
}

build_cluster_stack_images() {
  docker build \
    -t "${PROJECT_PREFIX}-backend:local" \
    --build-arg PYTHON_BASE_IMAGE="$PYTHON_BASE_IMAGE" \
    "$ROOT_DIR/im-backend/im-backend"
  docker build \
    -t "${PROJECT_PREFIX}-frontend-cluster:local" \
    --build-arg NODE_BASE_IMAGE="$NODE_BASE_IMAGE" \
    --build-arg NEXT_PUBLIC_BACKEND_URL="http://gateway:8080/" \
    --build-arg NEXT_PUBLIC_WEBSOCKET_URL="ws://gateway:8080/ws" \
    --build-arg NEXT_PUBLIC_BROWSER_BACKEND_URL="http://localhost:8080" \
    "$ROOT_DIR/im-frontend"
}

up_dev_stack() {
  NET="$(network_name)"
  SQLITE_VOL="$(volume_name sqlite_dev_data)"
  PIP_CACHE_VOL="$(volume_name pip_cache)"
  NPM_CACHE_VOL="$(volume_name npm_cache)"
  NODE_MODULES_VOL="$(volume_name frontend_node_modules)"

  ensure_network "$NET"
  ensure_volume "$SQLITE_VOL"
  ensure_volume "$PIP_CACHE_VOL"
  ensure_volume "$NPM_CACHE_VOL"
  ensure_volume "$NODE_MODULES_VOL"

  remove_container_if_exists "$(container_name frontend_dev)"
  remove_container_if_exists "$(container_name backend_dev)"

  docker run -d \
    --name "$(container_name backend_dev)" \
    --network "$NET" \
    --network-alias backend \
    -p 18000:8000 \
    -v "$ROOT_DIR:/workspace" \
    -v "$SQLITE_VOL:/data" \
    -v "$PIP_CACHE_VOL:/root/.cache/pip" \
    -w /workspace/im-backend/im-backend \
    -e IM_DEBUG=1 \
    -e IM_ALLOWED_HOSTS="localhost,127.0.0.1,backend" \
    -e IM_CORS_ALLOWED_ORIGINS="http://localhost:13000,http://127.0.0.1:13000" \
    -e IM_CSRF_TRUSTED_ORIGINS="http://localhost:13000,http://127.0.0.1:13000" \
    -e IM_SQLITE_PATH="/data/db.sqlite3" \
    "$PYTHON_BASE_IMAGE" \
    sh -lc "pip install --no-cache-dir -r requirements.txt && python manage.py migrate && python manage.py runserver 0.0.0.0:8000 --noreload" >/dev/null

  docker run -d \
    --name "$(container_name frontend_dev)" \
    --network "$NET" \
    --network-alias frontend \
    --add-host host.docker.internal:host-gateway \
    -p 13000:3000 \
    -v "$ROOT_DIR:/workspace" \
    -v "$NODE_MODULES_VOL:/workspace/im-frontend/node_modules" \
    -v "$NPM_CACHE_VOL:/root/.npm" \
    -w /workspace/im-frontend \
    -e NEXT_PUBLIC_BACKEND_URL="http://host.docker.internal:18000/" \
    -e NEXT_PUBLIC_WEBSOCKET_URL="ws://localhost:18000/ws" \
    -e NEXT_PUBLIC_BROWSER_BACKEND_URL="http://localhost:18000" \
    "$NODE_BASE_IMAGE" \
    sh -lc "npm install --legacy-peer-deps && npm run dev -- --hostname 0.0.0.0 --port 3000" >/dev/null

  echo "Started dev stack:"
  docker ps --filter "name=^/$(container_name backend_dev)$" --filter "name=^/$(container_name frontend_dev)$"
}

up_default_stack() {
  NET="$(network_name)"
  SQLITE_VOL="$(volume_name sqlite_data)"

  ensure_network "$NET"
  ensure_volume "$SQLITE_VOL"

  remove_container_if_exists "$(container_name frontend)"
  remove_container_if_exists "$(container_name backend)"

  docker run -d \
    --name "$(container_name backend)" \
    --network "$NET" \
    --network-alias backend \
    -p 8000:8000 \
    -v "$SQLITE_VOL:/data" \
    -e IM_DEBUG=0 \
    -e IM_ALLOWED_HOSTS="localhost,127.0.0.1,backend" \
    -e IM_CORS_ALLOWED_ORIGINS="http://localhost:3000,http://127.0.0.1:3000" \
    -e IM_CSRF_TRUSTED_ORIGINS="http://localhost:3000,http://127.0.0.1:3000" \
    -e IM_SQLITE_PATH="/data/db.sqlite3" \
    "${PROJECT_PREFIX}-backend:local" >/dev/null

  docker run -d \
    --name "$(container_name frontend)" \
    --network "$NET" \
    --network-alias frontend \
    -p 3000:3000 \
    -e NEXT_PUBLIC_BACKEND_URL="http://backend:8000/" \
    -e NEXT_PUBLIC_WEBSOCKET_URL="ws://backend:8000/ws" \
    -e NEXT_PUBLIC_BROWSER_BACKEND_URL="http://localhost:8000" \
    "${PROJECT_PREFIX}-frontend:local" >/dev/null

  echo "Started stack:"
  docker ps --filter "name=^/$(container_name backend)$" --filter "name=^/$(container_name frontend)$"
}

up_cluster_stack() {
  NET="$(network_name)"
  MYSQL_VOL="$(volume_name mysql_cluster_data)"
  REDIS_VOL="$(volume_name redis_cluster_data)"

  ensure_network "$NET"
  ensure_volume "$MYSQL_VOL"
  ensure_volume "$REDIS_VOL"

  for service in frontend gateway backend_a backend_b redis mysql; do
    remove_container_if_exists "$(container_name "$service")"
  done

  docker run -d \
    --name "$(container_name mysql)" \
    --network "$NET" \
    --network-alias mysql \
    -e MYSQL_DATABASE=im_system \
    -e MYSQL_ROOT_PASSWORD=im_local_root \
    -v "$MYSQL_VOL:/var/lib/mysql" \
    --health-cmd="mysqladmin ping -h 127.0.0.1 -pim_local_root" \
    --health-interval=10s \
    --health-timeout=5s \
    --health-retries=10 \
    "$MYSQL_IMAGE" \
    --default-authentication-plugin=mysql_native_password \
    --character-set-server=utf8mb4 \
    --collation-server=utf8mb4_unicode_ci >/dev/null

  docker run -d \
    --name "$(container_name redis)" \
    --network "$NET" \
    --network-alias redis \
    -v "$REDIS_VOL:/data" \
    --health-cmd="redis-cli ping" \
    --health-interval=10s \
    --health-timeout=5s \
    --health-retries=10 \
    "$REDIS_IMAGE" \
    redis-server --appendonly yes >/dev/null

  wait_for_health "$(container_name mysql)"
  wait_for_health "$(container_name redis)"

  for node in a b; do
    docker run -d \
      --name "$(container_name backend_$node)" \
      --network "$NET" \
      --network-alias "backend-$node" \
      -e IM_DEBUG=0 \
      -e IM_ALLOWED_HOSTS="localhost,127.0.0.1,gateway,backend-a,backend-b" \
      -e IM_CORS_ALLOWED_ORIGINS="http://localhost:3000,http://127.0.0.1:3000" \
      -e IM_CSRF_TRUSTED_ORIGINS="http://localhost:3000,http://127.0.0.1:3000" \
      -e IM_DB_ENGINE=mysql \
      -e IM_DB_NAME=im_system \
      -e IM_DB_USER=root \
      -e IM_DB_PASSWORD=im_local_root \
      -e IM_DB_HOST=mysql \
      -e IM_DB_PORT=3306 \
      -e IM_REDIS_URL="redis://redis:6379/0" \
      "${PROJECT_PREFIX}-backend:local" >/dev/null
  done

  docker run -d \
    --name "$(container_name gateway)" \
    --network "$NET" \
    --network-alias gateway \
    -p 8080:8080 \
    -v "$ROOT_DIR/deploy/nginx/nginx.cluster.conf:/etc/nginx/conf.d/default.conf:ro" \
    "$NGINX_IMAGE" >/dev/null

  docker run -d \
    --name "$(container_name frontend)" \
    --network "$NET" \
    --network-alias frontend \
    -p 3000:3000 \
    -e NEXT_PUBLIC_BACKEND_URL="http://gateway:8080/" \
    -e NEXT_PUBLIC_WEBSOCKET_URL="ws://gateway:8080/ws" \
    -e NEXT_PUBLIC_BROWSER_BACKEND_URL="http://localhost:8080" \
    "${PROJECT_PREFIX}-frontend-cluster:local" >/dev/null

  echo "Started cluster stack:"
  docker ps --filter "name=^/$(container_name mysql)$" --filter "name=^/$(container_name redis)$" --filter "name=^/$(container_name backend_a)$" --filter "name=^/$(container_name backend_b)$" --filter "name=^/$(container_name gateway)$" --filter "name=^/$(container_name frontend)$"
}

down_stack() {
  REMOVE_VOLUMES="${1:-0}"
  for service in frontend frontend_dev gateway backend backend_dev backend_a backend_b redis mysql; do
    remove_container_if_exists "$(container_name "$service")"
  done
  NET="$(network_name)"
  if docker network inspect "$NET" >/dev/null 2>&1; then
    docker network rm "$NET" >/dev/null || true
  fi
  if [ "$REMOVE_VOLUMES" = "1" ]; then
    for vol in sqlite_data sqlite_dev_data mysql_cluster_data redis_cluster_data pip_cache npm_cache frontend_node_modules; do
      if docker volume inspect "$(volume_name "$vol")" >/dev/null 2>&1; then
        docker volume rm "$(volume_name "$vol")" >/dev/null || true
      fi
    done
  fi
  echo "Stopped stack."
}

ps_stack() {
  docker ps --filter "name=^/$(container_name backend)$" \
            --filter "name=^/$(container_name backend_dev)$" \
            --filter "name=^/$(container_name backend_a)$" \
            --filter "name=^/$(container_name backend_b)$" \
            --filter "name=^/$(container_name mysql)$" \
            --filter "name=^/$(container_name redis)$" \
            --filter "name=^/$(container_name gateway)$" \
            --filter "name=^/$(container_name frontend)$" \
            --filter "name=^/$(container_name frontend_dev)$"
}

logs_stack() {
  SERVICE="${1:-}"
  if [ -z "$SERVICE" ]; then
    die "Usage: ./scripts/compose.sh logs <service>"
  fi
  docker logs -f "$(container_name "$SERVICE")"
}

USE_NATIVE_COMPOSE=0
if docker compose version >/dev/null 2>&1; then
  USE_NATIVE_COMPOSE=1
  COMPOSE_CMD="docker compose"
elif have_command docker-compose; then
  USE_NATIVE_COMPOSE=1
  COMPOSE_CMD="docker-compose"
fi

ARGS=""
while [ "$#" -gt 0 ]; do
  case "$1" in
    -f)
      [ "$#" -ge 2 ] || die "Missing compose file after -f"
      STACK_FILE="$2"
      shift 2
      ;;
    *)
      break
      ;;
  esac
done

[ "$#" -ge 1 ] || die "Usage: ./scripts/compose.sh [-f docker-compose.cluster.yml] <up|down|ps|logs> [args]"
COMMAND="$1"
shift || true

if [ "$USE_NATIVE_COMPOSE" = "1" ]; then
  if [ "$STACK_FILE" != "$DEFAULT_STACK" ]; then
    if [ "$COMPOSE_CMD" = "docker compose" ]; then
      exec docker compose -f "$STACK_FILE" "$COMMAND" "$@"
    fi
    exec docker-compose -f "$STACK_FILE" "$COMMAND" "$@"
  fi
  if [ "$COMPOSE_CMD" = "docker compose" ]; then
    exec docker compose "$COMMAND" "$@"
  fi
  exec docker-compose "$COMMAND" "$@"
fi

docker_access_check

BUILD_IMAGES=0
REMOVE_VOLUMES=0
for arg in "$@"; do
  [ "$arg" = "--build" ] && BUILD_IMAGES=1
  [ "$arg" = "-v" ] && REMOVE_VOLUMES=1
done

case "$COMMAND" in
  up)
    if [ "$STACK_FILE" = "$DEV_STACK" ]; then
      up_dev_stack
    elif [ "$STACK_FILE" = "$CLUSTER_STACK" ]; then
      [ "$BUILD_IMAGES" = "1" ] && build_cluster_stack_images
      up_cluster_stack
    else
      [ "$BUILD_IMAGES" = "1" ] && build_single_stack_images
      up_default_stack
    fi
    ;;
  down)
    down_stack "$REMOVE_VOLUMES"
    ;;
  ps)
    ps_stack
    ;;
  logs)
    logs_stack "$@"
    ;;
  *)
    die "Unsupported fallback command '$COMMAND'. Supported commands without Compose are: up, down, ps, logs."
    ;;
esac
