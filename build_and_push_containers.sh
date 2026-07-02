#!/bin/bash

set -e -x

docker buildx rm secure-edge-pro || true
docker buildx create --name secure-edge-pro \
                     --config buildkitd-secure-edge-pro.toml
docker buildx use secure-edge-pro
docker buildx build --platform linux/arm64/v8 --tag 192.168.140.1:5000/multivideoplayer --push .