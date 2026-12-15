#!/bin/sh
# Starts as root only to hand a mounted .env.hosted (readable by its owner alone) to the
# unprivileged user, then runs the command as that user. A host that starts the container as an
# unprivileged user of its own (Heroku) gets the command as it is.
set -eu
export HOME=/app  # libpq and the model library look in $HOME, not in the root folder
if [ "$(id -u)" != "0" ]; then
  exec "$@"
fi
if [ -f /run/env.hosted ]; then
  install -m 0400 -o app -g app /run/env.hosted /tmp/env.hosted
  export HOSTED_ENV_FILE=/tmp/env.hosted
fi
exec setpriv --reuid=app --regid=app --init-groups "$@"
