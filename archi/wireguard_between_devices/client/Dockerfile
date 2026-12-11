FROM alpine:3.20

RUN apk add --no-cache python3 wireguard-tools iproute2 bash

WORKDIR /app

COPY wg0.conf /etc/wireguard/wg0.conf
COPY client.py /app/client.py
COPY entrypoint.sh /entrypoint.sh
RUN chmod +x /entrypoint.sh

ENTRYPOINT ["/entrypoint.sh"]
