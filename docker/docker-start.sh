#!/usr/bin/env bash

set -euo pipefail

source "$(realpath "$(realpath "$(dirname "${BASH_SOURCE[0]}")")/../utils.sh")"
ensure_test_container

export DOCKER_TEST_NETWORK_NAME="pyinfra-examples-docker"

echo "Create Docker network..."
docker network create "$DOCKER_TEST_NETWORK_NAME"

echo "Starting Docker container..."
# --privileged so the Docker daemon installed by the deploy can actually start
# inside the test container.
run_test_container pyinfra-example-docker --privileged -p 9024:22

echo
echo "Docker container is now ready to run the pyinfra deploy, you can do this by running:"
echo
echo "    pyinfra inventories/docker.py deploy.py"
echo
echo "Once complete, don't forget to remove the Docker container and network using the ./docker-stop.sh script!"
