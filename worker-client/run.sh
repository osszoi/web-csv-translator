#!/usr/bin/env bash
set -e

SCRIPT_DIR="$(cd "$(dirname "$0")"; pwd -P)"

DOCKER_CMD="docker"
COMPOSE_CMD="docker compose"

install_nvidia_container_toolkit() {
  echo "Installing nvidia-container-toolkit..."
  curl -fsSL https://nvidia.github.io/libnvidia-container/gpgkey \
    | sudo gpg --dearmor -o /usr/share/keyrings/nvidia-container-toolkit-keyring.gpg
  curl -s -L https://nvidia.github.io/libnvidia-container/stable/deb/nvidia-container-toolkit.list \
    | sed 's#deb https://#deb [signed-by=/usr/share/keyrings/nvidia-container-toolkit-keyring.gpg] https://#g' \
    | sudo tee /etc/apt/sources.list.d/nvidia-container-toolkit.list
  sudo apt-get update -qq && sudo apt-get install -y nvidia-container-toolkit
  sudo nvidia-ctk runtime configure --runtime=docker
  sudo systemctl restart docker
  echo "nvidia-container-toolkit installed and Docker restarted."
}

detect_cuda() {
  USE_CUDA=false
  if ! command -v nvidia-smi &>/dev/null || ! nvidia-smi &>/dev/null 2>&1; then
    return
  fi
  echo "NVIDIA GPU detected."
  if $DOCKER_CMD info 2>/dev/null | grep -qi "nvidia"; then
    USE_CUDA=true
    echo "Docker GPU support ready — will use CUDA image."
  elif [ "$(uname -s)" = "Linux" ]; then
    echo "Docker GPU support not configured — installing nvidia-container-toolkit..."
    install_nvidia_container_toolkit
    if $DOCKER_CMD info 2>/dev/null | grep -qi "nvidia"; then
      USE_CUDA=true
      echo "Docker GPU support ready — will use CUDA image."
    else
      echo "Could not configure Docker GPU support. Falling back to CPU."
    fi
  else
    echo "Docker GPU support not available on this OS. Falling back to CPU."
  fi
}

detect_cuda

cd "$SCRIPT_DIR"

echo ""
echo -e "\033[1;33m⚠️  WARNING: First startup will take several minutes.\033[0m"
echo -e "\033[1;33m   LibreTranslate needs to download language models before the worker can connect.\033[0m"
echo -e "\033[1;33m   If LT_LOAD_ONLY is empty, this can take 5-10+ minutes. Grab a coffee.\033[0m"
echo ""

echo "Starting worker-client..."
if [ "$USE_CUDA" = "true" ]; then
  $COMPOSE_CMD -f docker-compose.yml -f docker-compose.cuda.yml up --build -d
else
  $COMPOSE_CMD up --build -d
fi

echo ""
echo -e "\033[1;32m✓ Worker is running. Logs: docker compose -f $SCRIPT_DIR/docker-compose.yml logs -f\033[0m"
