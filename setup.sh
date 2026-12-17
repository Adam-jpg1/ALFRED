#!/bin/sh
set -eu
umask 077
lscpu
free -h
df -h .
cat /etc/os-release
ls /dev/snd /dev/dri || true
arecord -l || true
aplay -l || true
if [ ! -e .env ]; then
  secret=$(openssl rand -hex 32)
  printf 'TOKEN=%s\n' "$secret" > .env
fi
docker compose up -d --build
