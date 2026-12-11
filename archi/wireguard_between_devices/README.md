# POC VPN Interne (WireGuard)

## Objectif de la POC

Au sein d'un labo ou d'une usine, par exemple, plusieurs équipements électroniques et calculateurs partagent souvent le **même switch Ethernet physique local**. Si un tiers ou un équipement malveillant se branche physiquement sur une prise RJ45 de ce switch, il accède immédiatement au réseau local physique.

Cette POC démontre comment **sécuriser et cloisonner les flux applicatifs internes sans modifier les applications métiers**, en déployant un **VPN WireGuard local** :

1. **Réseau de transport non sécurisé (le switch du labo)** : tous les équipements y sont connectés (simulé par un réseau Docker bridge `192.168.50.0/24`).
2. **Réseau privé virtuel chiffré (WireGuard `10.99.0.0/24`)** : seuls les équipements légitimes munis de leurs clés cryptographiques et d'un tunnel autorisé peuvent communiquer entre eux.
3. **Protection des services** : les services métiers (ici une API HTTP de télémétrie) n'écoutent que sur leur interface VPN et restent totalement inaccessibles depuis le réseau physique direct.
4. **Cloisonnement prouvé contre un attaquant** : un conteneur simulant un attaquant branché sur le switch peut pinger les adresses physiques, mais échoue systématiquement à joindre ou intercepter l'API métier.

## 1. Architecture

Tous les conteneurs sont branchés sur **un seul réseau Docker bridge** (`192.168.50.0/24`), qui représente le **switch Ethernet physique** du labo.

Le réseau privé sécurisé est formé au-dessus de ce switch par **WireGuard** (`10.99.0.0/24`).

```text
               +------------------------------------------------------+
               |  Switch labo / LAN Docker (192.168.50.0/24)          |
               +-----------+-------------------+-------------------+--+
                           |                   |                   |
                           |                   |                   |
                 +---------v------+   +--------v-------+   +-------v--------+
                 |   passerelle   |   |      api       |   |    attacker    |
                 | (192.168.50.2) |   | (192.168.50.10)|   | (192.168.50.99)|
                 +--------+-------+   +--------+-------+   +----------------+
                          |                    |             (aucun VPN,
                          | (Tunnel WG)        | (Tunnel WG)  port 8080 refusé)
                          +---------+----------+
                                    |
                          +---------v----------+
                          |       client       |
                          |  (192.168.50.20)   |
                          +--------------------+

                       Réseau WireGuard (10.99.0.0/24)
                       - Passerelle : 10.99.0.1
                       - API        : 10.99.0.2  (écoute HTTP 8080)
                       - Client     : 10.99.0.3  (requête l'API)
```

### Rôle des conteneurs

1. **`poc-passerelle` (192.168.50.2 / 10.99.0.1)** :
   - Point central WireGuard (écoute UDP 51820).
   - Déchiffre et route le trafic VPN entre les équipements autorisés.
2. **`poc-api` (192.168.50.10 / 10.99.0.2)** :
   - Exécute une API HTTP Python sur le port `8080`.
   - **Écoute exclusivement sur son adresse VPN `10.99.0.2`**.
   - Pare-feu `iptables` qui rejette toute tentative sur le port 8080 arrivant via l'interface physique `eth0`.
3. **`poc-client` (192.168.50.20 / 10.99.0.3)** :
   - Client autorisé possédant sa clé WireGuard.
   - Interroge l'API sur `http://10.99.0.2:8080/telemetry` toutes les 5 secondes.
4. **`poc-attacker` (192.168.50.99)** :
   - Simule un équipement tiers / attaquant branché sur le switch du labo.
   - N'a aucune clé WireGuard ni configuration VPN (aucun `NET_ADMIN`).
   - Tente d'accéder à l'API via son IP VPN et via son nom d'hôte Docker.

---

## 2. Prérequis : Vérifier le support de WireGuard sur l'hôte

WireGuard s'exécute dans l'espace noyau Linux de la machine hôte (les conteneurs bénéficient de la capacité `NET_ADMIN` pour créer et manipuler des interfaces réseau au sein de leur propre namespace, mais dépendent du module noyau de l'hôte).

Avant de lancer la POC pour la première fois sur une machine, vous pouvez vérifier en une seule commande que le noyau supporte WireGuard (sans avoir besoin d'installer `wireguard-tools` sur l'hôte) :

```bash
sudo ip link add dev wg-poc-test type wireguard && sudo ip link del dev wg-poc-test
```

- **Si la commande réussit sans rien afficher** : le module noyau est présent et opérationnel.
- **Si vous obtenez `Operation not supported` ou `Unknown device type`** : chargez le module avec `sudo modprobe wireguard`, puis relancez le test.

---

## 3. Démarrage et arrêt

### Lancer la POC
```bash
docker compose up -d
```

### Arrêter la POC
```bash
docker compose down
```

---

## 4. Commandes pour observer la démonstration

### A. Observer le client autorisé (succès 200)
```bash
docker logs -f poc-client
```
*Résultat attendu* : Le client reçoit la télémétrie (`sensor_id: THERMO-742`, `status: 200`).

### B. Observer la passerelle VPN (routage et trafic WireGuard)
```bash
docker logs -f poc-passerelle
```
*Résultat attendu* : La passerelle affiche le volume d'octets échangés (RX/TX) avec chaque pair (`api` et `client`) toutes les 10 secondes.

### C. Observer les logs de l'API HTTP
```bash
docker logs -f poc-api
```
*Résultat attendu* : L'API journalise les requêtes provenant de l'adresse WireGuard `10.99.0.3`.

### D. Observer le conteneur attaquant (échec systématique)
```bash
docker logs -f poc-attacker
```
*Résultat attendu* :
- `Test 1` (vers `10.99.0.2`) : `Connection reset by peer` (filtré par iptables / non routable).
- `Test 2` (vers `http://api:8080`) : `Connection refused` (l'API n'écoute pas sur `eth0`).

### E. Prouver que le conteneur attaquant est bien sur le même réseau physique
```bash
docker exec poc-attacker ping -c 3 192.168.50.10
```
*Résultat attendu* : Le ping Ethernet fonctionne à 100 %, prouvant qu'il est physiquement sur le même switch, mais sans accès au flux applicatif.

### F. Couper la passerelle pour vérifier l'absence de repli en clair
```bash
docker stop poc-passerelle
docker logs poc-client --tail 10
```
*Résultat attendu* : Le client autorisé perd la connexion (`timed out`). Aucun trafic ne bascule en clair.

Pour relancer la passerelle :
```bash
docker start poc-passerelle
```
Le client autorisé reprend ses échanges chiffrés automatiquement après quelques secondes.

---

## 5. Synchronisation au démarrage : fonctionnement actuel vs cible

### Comportement actuel (POC)
Dans `docker-compose.yml`, les services `api` et `client` utilisent une directive simple :
```yaml
depends_on:
  - passerelle
```
Sous Docker Compose, cela équivaut implicitement à `condition: service_started`. Compose attend uniquement que le moteur Docker ait **créé et lancé le processus** du conteneur `poc-passerelle`, sans attendre que son script `entrypoint.sh` ait terminé de monter l'interface `wg0` ni configuré les règles `iptables`.

Dans le cadre de cette POC, cela ne pose pas de problème car :
- WireGuard fonctionne en mode sans connexion (UDP) : l'interface `wg0` de l'API peut monter même si la passerelle n'est pas encore prête à répondre.
- Le client effectue des requêtes périodiques (boucle avec `sleep 5`) et gère les erreurs de connexion. Dès que la passerelle finit de s'initialiser, le handshake s'établit et les requêtes passent en 200 OK.

### Meilleure approche (Healthcheck)
En environnement de production ou pour une synchronisation stricte, la bonne pratique consisterait à définir une sonde de santé (`healthcheck`) sur la passerelle :
```yaml
# Exemple de configuration (non retenue pour garder la POC simple) :
passerelle:
  # ...
  healthcheck:
    test: ["CMD-SHELL", "wg show wg0 >/dev/null && iptables -C FORWARD -i wg0 -o wg0 -s 10.99.0.0/24 -d 10.99.0.0/24 -j ACCEPT"]
    interval: 2s
    timeout: 2s
    retries: 5

api:
  # ...
  depends_on:
    passerelle:
      condition: service_healthy
```
Cette sonde vérifierait que l'interface `wg0` est bien opérationnelle et que les règles de filtrage de transit sont appliquées **avant** d'ordonner le démarrage de l'`api` et du `client`.

> **Note :** Pour préserver la légèreté et la simplicité de la POC, nous laissons cette mécanique de `healthcheck` de côté : la tolérance aux pannes native du protocole WireGuard et les boucles de retry applicatives suffisent largement à garantir la convergence rapide du réseau.

---

## 6. Comprendre la configuration WireGuard : le concept clé de "Cryptokey Routing"

Une question revient souvent lorsqu'on configure un client WireGuard : **qu'est-ce qui indique dans la configuration qu'un `[Peer]` est une passerelle plutôt que le destinataire final ?**

La réponse est : **rien dans WireGuard ne qualifie un pair de "passerelle"**. WireGuard repose sur un principe fondamental appelé **Cryptokey Routing** (routage par clé cryptographique).

### A. Les 3 paramètres d'une section `[Peer]`

Prenons la configuration de l'API (`api/wg0.conf`) :

```ini
[Peer]
PublicKey = weryQZc2PNu1zj4TlRLaDbhCTqIi6B3NI2iPGu+yUTA=
Endpoint = 192.168.50.2:51820
AllowedIPs = 10.99.0.0/24
```

Chaque paramètre répond à une question précise :

| Paramètre | Rôle | Question à laquelle il répond |
|---|---|---|
| `PublicKey` | **Identité cryptographique** | *Qui est ce pair ?* |
| `Endpoint` | **Adresse physique/LAN** | *Où lui envoyer les paquets UDP chiffrés sur le réseau de transport ?* |
| `AllowedIPs` | **Table de routage interne & contrôle d'accès** | *Quelles IP virtuelles sont associées à ce pair ?* |

### B. Le rôle à double sens de `AllowedIPs`

Le nom `AllowedIPs` peut sembler trompeur : ce n'est pas seulement une liste d'adresses autorisées, c'est **la table de routage interne de WireGuard**.

Il fonctionne dans les deux sens :

1. **À l'émission (routage sortant) :**
   > *"Si je dois envoyer un paquet vers une IP comprise dans `AllowedIPs`, alors je dois le chiffrer avec la `PublicKey` de ce pair et l'expédier à son `Endpoint`."*
   Dans notre cas, `AllowedIPs = 10.99.0.0/24` signifie : pour joindre **n'importe quelle machine** du sous-réseau `10.99.0.0/24` (que ce soit `10.99.0.1`, `10.99.0.3`, ou une autre), confie le paquet chiffré à ce pair (`192.168.50.2:51820`). C'est précisément cela qui fait de lui une **passerelle** en pratique !

2. **À la réception (filtrage entrant / anti-spoofing) :**
   > *"Si je reçois un paquet chiffré et authentifié par cette `PublicKey`, je n'accepte de le décapsuler que si son adresse IP source interne appartient à `AllowedIPs`."*
   Par exemple, sur la passerelle, le pair `client` a `AllowedIPs = 10.99.0.3/32`. Si un attaquant parvenait à envoyer un paquet via ce tunnel en usurpant l'IP source `10.99.0.2`, la passerelle le rejetterait immédiatement.

### C. La chaîne complète : qui décide de quoi ?

Lorsqu'un conteneur envoie une requête (par exemple, le `client` vers `10.99.0.2:8080`) :

```text
[ Application Python ]
        |
        |  1. Envoie un paquet IP interne : Source 10.99.0.3 -> Destination 10.99.0.2
        v
[ Table de routage Linux (noyau) ]
        |  "Où envoyer 10.99.0.2 ?"
        |  Route trouvée : '10.99.0.0/24 dev wg0'
        v
[ Interface WireGuard wg0 (Cryptokey Routing) ]
        |  "Quel pair gère 10.99.0.2 ?"
        |  AllowedIPs correspondante : 10.99.0.0/24 -> Peer = passerelle (PublicKey wery...)
        |  Chiffrement du paquet interne.
        v
[ Enveloppe UDP externe (Linux / eth0) ]
        |  Source : 192.168.50.20 -> Destination : 192.168.50.2:51820 (Endpoint de la passerelle)
        v
[ Switch du labo (Réseau Docker 192.168.50.0/24) ]
```

À l'arrivée sur la passerelle :
1. La passerelle reçoit le paquet externe sur `eth0:51820`.
2. WireGuard vérifie la signature, déchiffre le paquet et vérifie que la source interne (`10.99.0.3`) est bien dans les `AllowedIPs` du client.
3. Le paquet interne en clair réapparaît dans la pile réseau du noyau Linux de la passerelle.
4. Linux constate que l'IP de destination est `10.99.0.2` (pas son IP locale `10.99.0.1`). Grâce à `net.ipv4.ip_forward=1` et aux règles `iptables`, Linux renvoie le paquet dans `wg0`.
5. WireGuard consulte à nouveau ses `AllowedIPs` : `10.99.0.2` correspond au pair de l'API. Il le rechiffre et l'expédie vers l'`Endpoint` de l'API (`192.168.50.10:port`).

Le concept à retenir : **Linux choisit l'interface (`wg0`), WireGuard choisit le pair via `AllowedIPs`, et la destination du paquet interne détermine si le pair agit comme récepteur final ou comme passerelle de transit.**

---

## 7. Topologie et rôle de la passerelle : choix d'architecture vs obligation

### A. La passerelle est-elle obligatoire ? Aurait-on pu faire du direct ?

**Non, la passerelle n'est pas obligatoire.** WireGuard est par nature un protocole **pair-à-pair (P2P)**. On aurait parfaitement pu concevoir cette POC avec seulement 2 conteneurs légitimes (`api` et `client`) connectés par un tunnel direct :

- Côté `client` : un `[Peer]` pointant directement vers l'API, avec `Endpoint = 192.168.50.10:51820` et `AllowedIPs = 10.99.0.2/32`.
- Côté `api` : un `[Peer]` avec la clé publique du client et `AllowedIPs = 10.99.0.3/32`, avec un `ListenPort = 51820`.

Dans ce cas :
- Aucun besoin d'un 3e équipement.
- Aucun besoin de `net.ipv4.ip_forward=1` nulle part : chaque machine est directement le destinataire final de ses paquets.

**Pourquoi alors avoir choisi une architecture avec passerelle centrale (topologie "Hub and Spoke") ?**
1. **Modélisation réaliste d'un labo** : dans un labo ou un réseau local, il y a souvent un calculateur central (passerelle / gateway) qui gère la politique de sécurité et par lequel on souhaite faire transiter et filtrer les flux entre équipements périphériques.
2. **Scalabilité des clés** : avec une passerelle centrale (hub), chaque nouvel équipement $N$ ne doit déclarer qu'**un seul pair** (la passerelle). Dans un maillage direct sans passerelle (full mesh), chaque équipement doit configurer les $N-1$ autres équipements, ce qui devient vite complexe à administrer à mesure que la flotte d'objets connecté.
3. **Contrôle et inspection** : la passerelle déchiffrant le trafic entre deux tunnels, elle constitue un point unique d'application de politiques (filtrage `iptables`, détection d'intrusion, métriques réseau globales).

### B. Qu'est-ce qui fait d'un nœud une passerelle ? (`ListenPort` vs `ip_forward`)

Dans `passerelle/wg0.conf`, la directive `ListenPort = 51820` ne fait **pas** à elle seule de ce conteneur une passerelle IP :
- **`ListenPort = 51820`** en fait simplement le **point de rendez-vous initial** (l'ancre réseau) pour que les clients sachent à quelle porte frapper sur le LAN physique.
- Ce qui en fait une **passerelle de routage**, c'est l'activation du transfert de paquets dans le noyau Linux :
  ```yaml
  sysctls:
    - net.ipv4.ip_forward=1
  ```
  combiné aux règles `iptables` de transit (`FORWARD`) entre interfaces. Si on retirait `net.ipv4.ip_forward=1`, la passerelle écouterait toujours sur `51820`, les tunnels `client <-> passerelle` et `api <-> passerelle` monteraient, mais **aucun paquet du client ne pourrait atteindre l'API à travers elle**.

### C. Comment la passerelle connaît-elle l'IP physique (LAN) de l'API et du Client ? (Apprentissage dynamique des Endpoints)

Dans `passerelle/wg0.conf`, on remarque que pour l'API et le client, **aucun paramètre `Endpoint` n'est renseigné** :

```ini
# Extrait de passerelle/wg0.conf :
[Peer]
PublicKey = qBmnjL4j6dZWiDAq9HfRbYz7DBpBAmxEoMYFvFRBFXA=
AllowedIPs = 10.99.0.2/32
# Pas de Endpoint !
```

Comment la passerelle sait-elle alors envoyer un paquet à l'API sur `192.168.50.10` ?

1. **Pas de protocole d'enregistrement complexe** : les équipements ne font pas de négociation complexe ni d'enregistrement de nom.
2. **Apprentissage automatique à la réception (Roaming / Endpoint Discovery)** :
   - Au démarrage, l'API et le client connaissent l'Endpoint fixe de la passerelle (`192.168.50.2:51820`).
   - L'API envoie un premier paquet UDP (un paquet de handshake, entretenu toutes les 15 secondes par `PersistentKeepalive = 15`).
   - Quand la passerelle reçoit ce paquet externe sur son port 51820, elle vérifie cryptographiquement que la signature correspond à la `PublicKey` de l'API.
   - Dès la validation réussie, WireGuard **mémorise en mémoire vive l'adresse IP et le port UDP source du paquet reçu** (par exemple `192.168.50.10:49661`).
3. **Réutilisation pour les envois ultérieurs** :
   - Lorsque la passerelle doit router un paquet à destination de `10.99.0.2`, elle consulte ses `AllowedIPs` pour trouver le pair API, puis consulte l'Endpoint dynamique qu'elle a appris pour expédier le paquet UDP chiffré vers `192.168.50.10:49661`.
   - Si l'API venait à changer d'adresse IP sur le switch ou à redémarrer sur un autre port éphémère, le prochain paquet valide envoyé par l'API mettrait automatiquement à jour cet Endpoint côté passerelle, sans aucune modification de fichier de configuration (mécanisme de *roaming* natif de WireGuard).

---

## Annexe : Génération des paires de clés WireGuard

WireGuard utilise des clés asymétriques sur la courbe elliptique Curve25519 (X25519) codées en Base64 (32 octets bruts).

Avec l'outil officiel `wireguard-tools` (`wg`) installé sur la machine hôte ou au sein d'un conteneur :

```bash
# Fixer les permissions pour protéger la clé privée
umask 077

# Générer la clé privée
wg genkey > private.key

# Dériver la clé publique correspondante
wg pubkey < private.key > public.key

# Afficher les clés
cat private.key
cat public.key
```

> **Rappel de sécurité :** Les clés fournies dans cette POC sont des clés de démonstration générées pour ce dépôt de test. En environnement réel, chaque équipement doit disposer de sa propre clé privée protégée (idéalement dans un élément sécurisé ou avec permissions restreintes `0600`), et celle-ci ne doit jamais être committée en clair dans un dépôt public.
