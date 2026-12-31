#!/usr/bin/env bash
set -e

REPO_URL="https://github.com/osszoi/web-csv-translator.git"
INSTALL_DIR="$HOME/web-csv-translator"

check_docker() {
  if ! command -v docker &>/dev/null; then
    echo "Docker not found."
    OS="$(uname -s)"
    if [ "$OS" = "Linux" ]; then
      echo "Attempting auto-install via get.docker.com..."
      curl -fsSL https://get.docker.com | sudo sh
      sudo usermod -aG docker "$USER"
      echo "Docker installed. NOTE: you may need to log out and back in for group changes to take effect."
      echo "Re-running as sudo for this session..."
      DOCKER_CMD="sudo docker"
    elif [ "$OS" = "Darwin" ]; then
      echo ""
      echo "Auto-install not supported on macOS."
      echo "Please install Docker Desktop from: https://www.docker.com/products/docker-desktop/"
      echo "Then re-run this script."
      exit 1
    else
      echo "Unknown OS: $OS. Please install Docker manually."
      exit 1
    fi
  else
    DOCKER_CMD="docker"
  fi
}

check_compose() {
  if $DOCKER_CMD compose version &>/dev/null 2>&1; then
    COMPOSE_CMD="$DOCKER_CMD compose"
  elif command -v docker-compose &>/dev/null; then
    COMPOSE_CMD="docker-compose"
  else
    echo "docker compose plugin not found. Installing..."
    if [ "$(uname -s)" = "Linux" ]; then
      sudo apt-get install -y docker-compose-plugin 2>/dev/null || \
      sudo yum install -y docker-compose-plugin 2>/dev/null || \
      { echo "Could not auto-install docker compose plugin. Please install it manually."; exit 1; }
      COMPOSE_CMD="$DOCKER_CMD compose"
    else
      echo "Please install the Docker Compose plugin and re-run."
      exit 1
    fi
  fi
}

clone_or_pull() {
  if [ -d "$INSTALL_DIR/.git" ]; then
    echo "Repo already exists at $INSTALL_DIR, pulling latest..."
    git -C "$INSTALL_DIR" pull
  else
    echo "Cloning repo to $INSTALL_DIR..."
    git clone "$REPO_URL" "$INSTALL_DIR"
  fi
}

setup_env() {
  ENV_FILE="$INSTALL_DIR/worker-client/.env"

  if [ -f "$ENV_FILE" ]; then
    echo "Found existing .env, skipping."
    return
  fi

  if [ -z "$SERVER_URL" ] || [ -z "$WORKER_TOKEN" ]; then
    echo "Set SERVER_URL and WORKER_TOKEN before running this script."
    exit 1
  fi

  cat > "$ENV_FILE" <<EOF
SERVER_URL=$SERVER_URL
WORKER_TOKEN=$WORKER_TOKEN
WORKER_NAME=$(hostname)
LT_LOAD_ONLY=
EOF

  echo "Created .env (worker name: $(hostname))"
}

main() {
  check_docker
  check_compose
  clone_or_pull
  setup_env
  bash "$INSTALL_DIR/worker-client/run.sh"
}

main
