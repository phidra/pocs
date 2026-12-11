#!/usr/bin/env python3
import time
import urllib.request
import urllib.error
import json

TARGET_URL = "http://10.99.0.2:8080/telemetry"
INTERVAL_SECONDS = 5

print(f"[client-autorise] Demarrage du client autorise. Cible : {TARGET_URL}", flush=True)

# Petite attente initiale pour laisser le temps au tunnel de monter
time.sleep(2)

while True:
    try:
        req = urllib.request.Request(TARGET_URL)
        with urllib.request.urlopen(req, timeout=3) as resp:
            data = json.loads(resp.read().decode("utf-8"))
            print(f"[client-autorise] SUCCES ({resp.status}) -> Télémétrie reçue : {data}", flush=True)
    except urllib.error.URLError as e:
        print(f"[client-autorise] ECHEC -> Connexion impossible : {e.reason}", flush=True)
    except Exception as e:
        print(f"[client-autorise] ERREUR -> {e}", flush=True)

    time.sleep(INTERVAL_SECONDS)
