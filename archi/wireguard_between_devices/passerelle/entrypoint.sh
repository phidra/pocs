#!/usr/bin/env bash
set -e

echo "[passerelle] Verification de l'IP forwarding..."
cat /proc/sys/net/ipv4/ip_forward

echo "[passerelle] Demarrage de WireGuard (wg0)..."
wg-quick up wg0

echo "[passerelle] Configuration du pare-feu (iptables)..."
# Politique par defaut
iptables -F FORWARD

# Autoriser le transit entre interfaces wg0 pour le reseau VPN 10.99.0.0/24
iptables -A FORWARD -i wg0 -o wg0 -s 10.99.0.0/24 -d 10.99.0.0/24 -j ACCEPT

# Autoriser les paquets etablis/relies
iptables -A FORWARD -m conntrack --ctstate RELATED,ESTABLISHED -j ACCEPT

echo "[passerelle] Passerelle VPN operationnelle (10.99.0.1)."
wg show wg0

# Demarrage du script de monitoring regulier pour journaliser le trafic
exec python3 -u /app/monitor.py
