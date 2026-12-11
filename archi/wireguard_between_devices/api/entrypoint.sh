#!/usr/bin/env bash
set -e

echo "[api] Demarrage de WireGuard (wg0)..."
wg-quick up wg0

echo "[api] Configuration du filtrage local (iptables)..."
# Autoriser le trafic sur l'interface de loopback
iptables -A INPUT -i lo -j ACCEPT
# Autoriser les connexions existantes
iptables -A INPUT -m conntrack --ctstate RELATED,ESTABLISHED -j ACCEPT
# Autoriser le port HTTP (8080) UNIQUEMENT sur wg0
iptables -A INPUT -i wg0 -p tcp --dport 8080 -j ACCEPT
# Bloquer toute tentative d'acces au port 8080 venant de eth0 (reseau physique/Docker)
iptables -A INPUT -i eth0 -p tcp --dport 8080 -j REJECT --reject-with tcp-reset

echo "[api] WireGuard configure avec succes. Interface wg0 :"
wg show wg0

echo "[api] Lancement du service API Python..."
exec python3 -u /app/server.py
