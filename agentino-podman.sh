#!/bin/sh

PORT='8080'

if [ "$(pwd)" = "$HOME" ]; then
  printf 'Montare %s con :z è sconsigliato\n' "$HOME" >&2
  exit 1
fi

exec podman run --rm -it \
  --init \
  --pull newer \
  --network=pasta:-T,$PORT \
  --volume "$HOME/.local/bin/agentino.py:/agentino.py:ro,z" \
  --volume "$(pwd):/workspace:z" \
  --workdir /workspace \
  registry.fedoraproject.org/fedora-toolbox:latest \
  python3 /agentino.py "$@"
