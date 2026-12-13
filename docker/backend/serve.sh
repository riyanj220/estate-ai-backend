#!/bin/sh
# One Daphne process (the live channel layer is in memory, so never more). No access log: it
# would record query strings (AD-26). Listens inside the Docker network only.
set -eu
exec daphne --access-log /dev/null \
  --websocket-max-message-size 1024 --websocket-max-frame-size 1024 \
  -b 0.0.0.0 -p 8000 config.asgi:application
