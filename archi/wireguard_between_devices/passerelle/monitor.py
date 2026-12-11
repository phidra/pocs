#!/usr/bin/env python3
import time
import subprocess
import os

INTERVAL_SECONDS = int(os.environ.get("STATUS_INTERVAL", "10"))

print("[passerelle] Boucle de monitoring de la passerelle demarree.", flush=True)

while True:
    time.sleep(INTERVAL_SECONDS)
    timestamp = time.strftime("%Y-%m-%d %H:%M:%S")
    try:
        # Recuperer les stats de transfert WireGuard
        # wg show wg0 transfer donne : <peer_pubkey>\t<rx_bytes>\t<tx_bytes>
        transfer_out = subprocess.check_output(["wg", "show", "wg0", "transfer"], text=True).strip()

        # Mapping simple des cles publiques vers les noms logiques
        names = {
            "qBmnjL4j6dZWiDAq9HfRbYz7DBpBAmxEoMYFvFRBFXA=": "api (10.99.0.2)",
            "T3yv2BYb14ENg1BB3Cuy0IoRCzc7acfLnAgBiFfwaFE=": "client (10.99.0.3)",
        }

        stats = []
        for line in transfer_out.splitlines():
            parts = line.split()
            if len(parts) == 3:
                pubkey, rx, tx = parts
                peer_name = names.get(pubkey, pubkey[:10] + "...")
                stats.append(f"{peer_name}: RX={rx}B, TX={tx}B")

        status_line = " | ".join(stats) if stats else "aucun pair connecte"
        print(f"[passerelle] {timestamp} | Statut WireGuard : {status_line}", flush=True)
    except Exception as e:
        print(f"[passerelle] {timestamp} | Erreur monitoring : {e}", flush=True)
