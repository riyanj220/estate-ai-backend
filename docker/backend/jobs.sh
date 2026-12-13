#!/bin/sh
# Local mode: the scheduled jobs (flags, then data retention), once a day.
while true; do
  python manage.py run_flags || echo "run_flags failed"
  python manage.py run_retention || echo "run_retention failed"
  sleep 86400
done
