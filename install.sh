#!/bin/sh

mkdir -p "$HOME"/.local/bin

cp agentino.py agentino-podman.sh "$HOME"/.local/bin/
chmod 744 "$HOME"/.local/bin/agentino.py
chmod 744 "$HOME"/.local/bin/agentino-podman.sh
