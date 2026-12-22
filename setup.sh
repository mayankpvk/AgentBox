
#!/usr/bin/env bash

set -euo pipefail

# Move to the project root
PROJECT_DIR="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd)"
cd "$PROJECT_DIR"

echo "=================================="
echo "       Setting up AgentBox"
echo "=================================="

# Check Python version
if ! command -v python3 >/dev/null 2>&1; then
    echo "ERROR: Python 3 is not installed."
    exit 1
fi

PYTHON_VERSION="$(python3 -c 'import sys; print(f"{sys.version_info.major}.{sys.version_info.minor}")')"

if ! python3 -c 'import sys; sys.exit(0 if sys.version_info >= (3, 12) else 1)'; then
    echo "ERROR: Python 3.12 or later is required. Found: $PYTHON_VERSION"
    exit 1
fi

echo "Python version: $PYTHON_VERSION"

# Check Docker
if ! command -v docker >/dev/null 2>&1; then
    echo "ERROR: Docker is not installed."
    exit 1
fi

if ! docker info >/dev/null 2>&1; then
    echo "ERROR: Docker is not running or the current user cannot access it."
    echo "Ensure Docker is running and your user has Docker access."
    exit 1
fi

echo "Docker is available."

# Create virtual environment
if [ ! -d ".venv" ]; then
    echo "Creating Python virtual environment..."
    python3 -m venv .venv
fi

PYTHON="$PROJECT_DIR/.venv/bin/python"
PIP="$PROJECT_DIR/.venv/bin/pip"

# Install dependencies
echo "Installing Python dependencies..."
"$PIP" install -r requirements.txt

# Install AgentBox
echo "Installing AgentBox..."
"$PIP" install -e .

# Build sandbox image
echo "Building Docker sandbox image..."
docker build \
    -f Dockerfile.sandbox \
    -t agentbox-sandbox:latest \
    .

echo "=================================="
echo "AgentBox setup completed!"
echo "=================================="
echo "Run agents using:"
echo "./agentbox run --task examples/task.json --policy examples/policy.yaml --out trace.json"
