#!/usr/bin/env python3
import time
import urllib.request
import urllib.error
import socket

TARGET_VPN_URL = "http://10.99.0.2:8080/telemetry"
TARGET_LAN_URL = "http://api:8080/telemetry"
INTERVAL_SECONDS = 5

print("[attacker] Demarrage du conteneur ATTACKER (aucun VPN configure).", flush=True)
print(
    "[attacker] Il partage pourtant le meme reseau Docker ('switch labo') avec api, passerelle et client.", flush=True
)

# Attente initiale
time.sleep(3)

while True:
    print("-" * 60, flush=True)

    # 1. Tentative d'atteindre l'IP VPN directement
    print(f"[attacker] Test 1 : Requete vers l'IP VPN ({TARGET_VPN_URL})...", flush=True)
    try:
        req = urllib.request.Request(TARGET_VPN_URL)
        with urllib.request.urlopen(req, timeout=3) as resp:
            print(f"[attacker] INATTENDU : reponse reçue ({resp.status})", flush=True)
    except urllib.error.URLError as e:
        print(f"[attacker] ECHEC ATTENDU : {e.reason}", flush=True)
    except Exception as e:
        print(f"[attacker] ECHEC ATTENDU : {e}", flush=True)

    # 2. Tentative d'atteindre l'IP Docker / nom d'hote du conteneur API
    print(f"[attacker] Test 2 : Requete vers l'adresse Docker LAN ({TARGET_LAN_URL})...", flush=True)
    try:
        req = urllib.request.Request(TARGET_LAN_URL)
        with urllib.request.urlopen(req, timeout=3) as resp:
            print(f"[attacker] INATTENDU : reponse reçue ({resp.status})", flush=True)
    except urllib.error.URLError as e:
        print(f"[attacker] ECHEC ATTENDU : {e.reason}", flush=True)
    except Exception as e:
        print(f"[attacker] ECHEC ATTENDU : {e}", flush=True)

    time.sleep(INTERVAL_SECONDS)
