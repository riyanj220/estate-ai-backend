#!/bin/sh
# One Daphne process (the live channel layer is in memory, so never more). No access log: it
# would record query strings (AD-26). A hosting service
# names the port in $PORT.
set -eu
exec daphne --access-log /dev/null \
  --websocket-max-message-size 1024 --websocket-max-frame-size 1024 \
  -b 0.0.0.0 -p "${PORT:-8000}" config.asgi:application
