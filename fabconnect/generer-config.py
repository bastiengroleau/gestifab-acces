#!/usr/bin/env python3
"""Configuration signée intégrée au logiciel FabConnect (v3.11). Demande PyNaCl (pip install pynacl).

    python3 generer-config.py --cles
        Crée une paire de clés de signature pour l'entreprise. Affiche la clé publique (à mettre dans marque.json,
        « signing_public_key ») et la clé privée (secret GitHub FABCONNECT_SIGNING_KEY, jamais dans le dépôt).

    FABCONNECT_SIGNING_KEY=… python3 generer-config.py marque.json assistance|agent|console   (une fois par variante)
        Affiche la configuration signée (base64) à passer à la compilation dans FABCONNECT_CUSTOM.

Variantes :
  assistance  portable, reçoit seulement, réglages verrouillés, rien à installer, chaque connexion à accepter d'un clic ;
  agent       installé (service), reçoit seulement, réglages verrouillés, mot de passe permanent posé par le script
              de déploiement ; le serveur GESTIFAB coupe toute session sans autorisation signée ;
  console     techniciens : se connecte seulement, ne reçoit pas.
Format : celui de RustDesk (signature ed25519 « combinée » puis base64), lu par read_custom_client.
"""
import base64
import json
import os
import re
import sys

try:
    from nacl.signing import SigningKey
except ImportError:
    sys.exit("ÉCHEC : pip install pynacl")

if sys.argv[1:2] == ["--cles"]:
    sk = SigningKey.generate()
    print("signing_public_key (marque.json) :", base64.b64encode(bytes(sk.verify_key)).decode())
    print("FABCONNECT_SIGNING_KEY (secret GitHub, à garder) :", base64.b64encode(bytes(sk)).decode())
    sys.exit(0)

brand = json.load(open(sys.argv[1], encoding="utf-8"))
variant = sys.argv[2]
secret = os.environ.get("FABCONNECT_SIGNING_KEY", "")
if not secret:
    sys.exit("ÉCHEC : FABCONNECT_SIGNING_KEY absent.")
sk = SigningKey(base64.b64decode(secret))
if base64.b64encode(bytes(sk.verify_key)).decode() != brand.get("signing_public_key"):
    sys.exit("ÉCHEC : la clé privée ne correspond pas à signing_public_key de marque.json.")

name = re.sub(r"[^A-Za-z0-9]", "", brand["app_name"])[:24]
api = brand["api_url"].rstrip("/")
if not api.startswith("https://"):
    sys.exit("ÉCHEC : api_url doit commencer par https://")
server = {"custom-rendezvous-server": brand["server_host"], "relay-server": brand["server_host"], "key": brand["server_key"], "api-server": api}
locked = {"disable-ab": "Y", "disable-account": "Y"}
if variant == "assistance":
    hard = {**locked, "conn-type": "incoming", "disable-settings": "Y", "disable-installation": "Y", "disable-change-id": "Y"}
    override = {**server, "approve-mode": "click", "allow-remote-config-modification": "N"}
elif variant == "agent":
    hard = {**locked, "conn-type": "incoming", "disable-settings": "Y", "disable-change-id": "Y"}
    # Le script de déploiement (administrateur seulement) doit pouvoir poser le mot de passe permanent (--password).
    override = {**server, "allow-remote-config-modification": "N",
                "allow-command-line-settings-when-settings-disabled": "Y"}
elif variant == "console":
    hard = {**locked, "conn-type": "outgoing"}
    override = dict(server)
else:
    sys.exit("Variante : assistance, agent ou console.")

config = {"app-name": name, "override-settings": override, "default-settings": {}, **hard}
signed = sk.sign(json.dumps(config, separators=(",", ":")).encode())  # signature (64 octets) + message
print(base64.b64encode(bytes(signed)).decode())
