#!/usr/bin/env python3
import json
import time
from http.server import HTTPServer, BaseHTTPRequestHandler


class SensorAPIHandler(BaseHTTPRequestHandler):
    def do_GET(self):
        client_ip = self.client_address[0]
        timestamp = time.strftime("%Y-%m-%d %H:%M:%S")

        if self.path == "/health":
            body = {"status": "ok", "source_ip": client_ip, "timestamp": timestamp}
            code = 200
        elif self.path == "/telemetry":
            body = {
                "sensor_id": "THERMO-742",
                "temperature_celsius": 42.5,
                "battery_level": 87,
                "source_ip": client_ip,
                "timestamp": timestamp,
            }
            code = 200
        else:
            body = {"error": "not found"}
            code = 404

        resp_bytes = json.dumps(body, indent=2).encode("utf-8")
        self.send_response(code)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(resp_bytes)))
        self.end_headers()
        self.wfile.write(resp_bytes)

        print(
            f"[api-http] {timestamp} | Requete recue: {self.command} {self.path} depuis {client_ip} -> Reponse {code}",
            flush=True,
        )

    def log_message(self, format, *args):
        # Desactive le format par defaut de BaseHTTPRequestHandler pour garder des logs clairs
        pass


if __name__ == "__main__":
    # Ecoute EXCLUSIVEMENT sur l'adresse WireGuard 10.99.0.2, port 8080
    host = "10.99.0.2"
    port = 8080
    print(f"[api] Demarrage du serveur HTTP sur {host}:{port} (reseau VPN uniquement)...", flush=True)
    server = HTTPServer((host, port), SensorAPIHandler)
    server.serve_forever()
