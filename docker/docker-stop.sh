#!/usr/bin/env bash

set -euo pipefail

export DOCKER_TEST_NETWORK_NAME="pyinfra-examples-docker"

docker rm -f pyinfra-example-docker
docker network rm "$DOCKER_TEST_NETWORK_NAME"
