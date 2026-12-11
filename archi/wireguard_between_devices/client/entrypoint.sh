#!/usr/bin/env bash
set -e

echo "[client-autorise] Demarrage de WireGuard (wg0)..."
wg-quick up wg0

echo "[client-autorise] WireGuard configure avec succes. Interface wg0 :"
wg show wg0

echo "[client-autorise] Lancement du script client Python..."
exec python3 -u /app/client.py
