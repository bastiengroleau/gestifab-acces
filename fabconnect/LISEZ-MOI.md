# Fabrique FabConnect (v3.11)

La fabrique produit le logiciel FabConnect **au nom, au logo et aux couleurs** d'une entreprise, pour Windows,
Android et Linux, à partir du code libre de RustDesk (AGPL-3.0). Elle tourne dans un dépôt GitHub **public**,
séparé de GESTIFAB (qui reste privé et ne contient aucun code RustDesk).

> Rien ici n'a pu être compilé depuis l'environnement de Claude : la première fabrication est la preuve de concept
> (phase 0 du plan). Le script de marque a été essayé sur le code actuel de RustDesk : les 12 modifications passent.

## Ce qui est fabriqué

Une seule fabrication donne trois comportements, choisis au lancement :

| Fichier | Comportement | Réglages |
|---|---|---|
| `<Nom>.exe` (portable) · `.apk` · `.deb` non installé | **Assistance** | Reçoit seulement, rien à installer, chaque connexion à accepter d'un clic, réglages verrouillés |
| `<Nom>.msi` installé (service) | **Agent** | Reçoit seulement, réglages verrouillés, mot de passe permanent posé par le script de déploiement |
| copie renommée `<Nom>-console.exe` | **Console** des techniciens | Se connecte seulement, ouverte par le bouton « Se connecter » de GESTIFAB |
| `<Nom>-<version>-aarch64.dmg` (Mac M1 à M4) · `-x86_64.dmg` (Mac Intel) | **Console** des techniciens, toujours | Application `<Nom>.app`, lien `<nom>://`. Sur Mac, il n'y a ni Assistance ni Agent |

Dans tous les cas, le logiciel est verrouillé sur le serveur de l'entreprise (adresse et clé publique) et envoie
sa présence et le journal des connexions à GESTIFAB (adresse de l'API). Il affiche toujours qu'une session est en
cours : aucun mode invisible.

## Installation (une fois)

1. Sur GitHub, **forker** `rustdesk/rustdesk` sous le compte GESTIFAB, nommer le fork `gestifab-acces`, le laisser **public**.
2. Copier dans le fork :
   - `appliquer-marque.py` et `generer-config.py` dans un dossier `fabconnect/` ;
   - les deux workflows de `.github/workflows/` (ce dossier) dans `.github/workflows/` du fork.
3. Créer la clé de signature des configurations :

   ```bash
   pip install pynacl pillow
   python3 fabconnect/generer-config.py --cles
   ```

   - la **clé publique** va dans `marque.json` (`signing_public_key`) ;
   - la **clé privée** va dans les secrets du fork : *Settings › Secrets and variables › Actions › New secret*,
     nom `FABCONNECT_SIGNING_KEY`. Elle ne doit jamais être écrite dans le dépôt.
4. Dans *Settings › Actions › General*, autoriser les workflows à écrire (*Read and write permissions*).
5. Dans *Settings › General › Releases*, laisser **décochée** l'option *Enable release immutability* : la fabrication
   ajoute les fichiers un par un à la publication, ce qu'une publication immuable refuse (« Cannot upload assets to
   an immutable release »). Une étiquette déjà publiée en mode immuable ne peut plus servir : prendre la suivante.

## Fabriquer pour une entreprise

1. Créer `marques/<code>/` dans le fork avec :
   - `marque.json` (voir `marque.exemple.json`) : nom (lettres et chiffres, ex. `SDLConnect`), couleurs, adresse du serveur,
     clé publique du serveur (`id_ed25519.pub`), adresse de l'API (la copie GESTIFAB de l'entreprise), `signing_public_key` ;
   - `logo.png` carré, 512 × 512 ou plus.
   Ce sont les mêmes valeurs que dans GESTIFAB › Paramètres › FabConnect.
2. *Actions › « FabConnect : marque » › Run workflow* : marque = `<code>`, version = `fabconnect-<code>-1.0.0`.
3. L'étape 1 crée la branche `fabrique/<code>` (code modifié, public) puis lance l'étape 2. La compilation prend
   environ une heure ; les fichiers arrivent dans *Releases* sous l'étiquette choisie.
4. Copier les liens des fichiers dans GESTIFAB › Paramètres › FabConnect › Téléchargements, avec le lien du code
   source (`https://github.com/<compte>/gestifab-acces/tree/fabrique/<code>`), obligatoire pour la licence.

Le nom du logiciel détermine le lien d'ouverture (`sdlconnect://`) : il doit être identique dans GESTIFAB
(Paramètres › FabConnect › Lien d'ouverture).

## Signature du code

Les fichiers ne sont pas signés pour l'instant (décision du 2026-12-05) : Windows SmartScreen affichera
« Éditeur inconnu » et certains antivirus peuvent bloquer un logiciel de contrôle à distance non signé. Prévoir un
certificat de signature au nom de GESTIFAB avant la diffusion aux clients (secrets prévus par la fabrication
officielle de RustDesk : `SIGN_BASE_URL`, etc.).

### Mac

Sans compte Apple Developer, l'application Mac porte seulement une signature locale. Au premier lancement, macOS
la bloque : *Réglages Système › Confidentialité et sécurité*, en bas, « Ouvrir quand même » (une seule fois).
Pour la distribuer aux clients : compte Apple Developer, puis les secrets prévus par la fabrication officielle
(`MACOS_P12_BASE64`, `MACOS_P12_PASSWORD`, `MACOS_CODESIGN_IDENTITY`, `MACOS_NOTARIZE_JSON`) : l'application est
alors signée et notariée.

Si la fabrication pour Mac M1 à M4 (`aarch64-apple-darwin`) est annulée avec « The job was not acquired by Runner »,
c'est un manque de machines Mac chez GitHub : ouvrir la fabrication et cliquer *Re-run failed jobs*. Le `.dmg`
s'ajoute à la même publication.

## Mises à jour de RustDesk

Synchroniser le fork avec `rustdesk/rustdesk` (*Sync fork*), puis relancer la marque. Si RustDesk a changé les
fichiers visés, le script s'arrête et nomme le motif à adapter ; rien n'est fabriqué à moitié.

## Licence et marque

- RustDesk est sous **AGPL-3.0** : le code modifié (branche `fabrique/<code>`) reste public et le lien est donné
  à chaque utilisateur (page Assistance de GESTIFAB).
- Le nom et le logo RustDesk sont retirés de l'interface et des icônes. La mention « basé sur RustDesk » reste dans
  la page Assistance, sans logo.
- Consultation d'un avocat en propriété intellectuelle conseillée avant de revendre le module à des clients.
