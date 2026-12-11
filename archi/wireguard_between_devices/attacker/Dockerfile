FROM alpine:3.20

RUN apk add --no-cache python3 curl iproute2 iputils bash

WORKDIR /app

COPY attacker.py /app/attacker.py

CMD ["python3", "-u", "/app/attacker.py"]
