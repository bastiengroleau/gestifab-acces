#!/usr/bin/env python3
"""Applique la marque d'une entreprise à une copie du code source de RustDesk (v3.11, fabrique FabConnect).

    python3 appliquer-marque.py <dossier rustdesk> <marque.json>

Ce que fait le script (tout est visible dans le diff du dépôt public, comme l'exige la licence AGPL-3.0) :
  1. libs/hbb_common/src/config.rs : nom du logiciel, serveur et clé publique par défaut ;
  2. src/common.rs : remplace la clé publique qui vérifie la configuration intégrée (celle de RustDesk Pro) par la
     clé de l'entreprise, et lit l'une des trois configurations signées intégrées à la compilation
     (FABCONNECT_CUSTOM_ASSISTANCE, _AGENT, _CONSOLE) : serveur, API GESTIFAB, réglages verrouillés ;
  3. flutter/lib/common.dart : couleurs ;
  4. icônes (Windows, Linux, Android, Mac) tirées du logo PNG carré (Pillow) ;
  5. application Mac : nom, identifiant et lien d'ouverture de la marque ; sur Mac, c'est toujours la Console.
Le .msi prend le nom de libs/hbb_common (étape « Build msi » de flutter-build.yml, sur master : GitHub interdit à
la fabrication de modifier un workflow).
Le nom et le logo de RustDesk disparaissent de l'interface : le logiciel affiche le nom de l'entreprise partout où
RustDesk affiche son nom d'application. La mention « basé sur RustDesk, AGPL-3.0 » reste sur la page Assistance.
"""
import json
import pathlib
import re
import sys

ROOT = pathlib.Path(sys.argv[1]).resolve()
BRAND = json.loads(pathlib.Path(sys.argv[2]).read_text(encoding="utf-8"))
done, failed = [], []


def tech_name(name: str) -> str:
    """Nom technique : lettres et chiffres seulement (sert au lien d'ouverture, aux dossiers et au service)."""
    out = re.sub(r"[^A-Za-z0-9]", "", name)
    if not out or not out[0].isalpha():
        sys.exit("ÉCHEC : le nom du logiciel doit commencer par une lettre (lettres et chiffres).")
    return out[:24]


def patch(rel: str, pattern: str, repl: str, what: str, flags=0, required=True):
    path = ROOT / rel
    if not path.is_file():
        (failed if required else done).append(f"{what} : fichier absent ({rel})")
        return
    text = path.read_text(encoding="utf-8")
    new, n = re.subn(pattern, repl, text, flags=flags)
    if n == 0:
        (failed if required else done).append(f"{what} : motif introuvable dans {rel}")
        return
    path.write_text(new, encoding="utf-8")
    done.append(f"{what} ({rel}, {n} endroit{'s' if n > 1 else ''})")


def hex_argb(color: str, alpha: str = "FF") -> str:
    c = color.lstrip("#").upper()
    if not re.fullmatch(r"[0-9A-F]{6}", c):
        sys.exit(f"ÉCHEC : couleur invalide {color}")
    return f"0x{alpha}{c}"


if "fabconnect_custom" in (ROOT / "src/common.rs").read_text(encoding="utf-8"):
    sys.exit("ÉCHEC : marque déjà appliquée à ce dossier. Repartez d'une copie propre du code de RustDesk.")
name = tech_name(BRAND["app_name"])
host = BRAND["server_host"].strip()
key = BRAND["server_key"].strip()
if not re.fullmatch(r"[A-Za-z0-9+/=]{40,60}", key):
    sys.exit("ÉCHEC : server_key doit être le contenu de id_ed25519.pub du serveur.")

# 1. Nom, serveur et clé par défaut
patch("libs/hbb_common/src/config.rs", r'(APP_NAME: RwLock<String> = RwLock::new\(")[^"]*("\.to_owned\(\)\))', rf"\g<1>{name}\g<2>", "nom du logiciel")
patch("libs/hbb_common/src/config.rs", r'(pub const RENDEZVOUS_SERVERS: &\[&str\] = &\[)[^\]]*(\];)', rf'\g<1>"{host}"\g<2>', "serveur par défaut")
patch("libs/hbb_common/src/config.rs", r'(pub const RS_PUB_KEY: &str = ")[^"]*(";)', rf"\g<1>{key}\g<2>", "clé publique du serveur")

# 2. Configuration signée intégrée (clé de vérification de l'entreprise)
signing_pub = BRAND.get("signing_public_key", "").strip()
if not re.fullmatch(r"[A-Za-z0-9+/=]{43,44}", signing_pub):
    sys.exit("ÉCHEC : signing_public_key manquante (generer-config.py --cles la crée).")
patch("src/common.rs", r'(fn read_custom_client\(config: &str\) \{.*?const KEY: &str = ")[^"]*(";)', rf"\g<1>{signing_pub}\g<2>", "clé de vérification de la configuration", flags=re.S)
# Une seule fabrication, trois comportements choisis au lancement : Console si le fichier s'appelle *console*,
# Agent si le logiciel est installé (service), Assistance sinon (portable, Android).
patch("src/common.rs", r'(pub fn load_custom_client\(\) \{\n)',
      "\\g<1>    // FabConnect : configuration signée intégrée à la compilation (serveur, API GESTIFAB, réglages verrouillés).\n"
      "    if let Some(data) = fabconnect_custom() {\n"
      "        read_custom_client(data.trim());\n"
      "        return;\n"
      "    }\n", "lecture de la configuration intégrée")
patch("src/common.rs", r'(\npub fn load_custom_client\(\) \{)',
      "\n/// FabConnect : configuration selon la variante (Console, Agent installé, Assistance portable).\n"
      "fn fabconnect_custom() -> Option<&'static str> {\n"
      "    let mut exe = std::env::current_exe()\n"
      "        .ok()\n"
      "        .and_then(|p| p.file_name().map(|n| n.to_string_lossy().to_lowercase()))\n"
      "        .unwrap_or_default();\n"
      "    // Mac : toujours la Console (les Mac servent aux techniciens, pas à recevoir de l'aide).\n"
      "    if cfg!(target_os = \"macos\") {\n"
      "        return option_env!(\"FABCONNECT_CUSTOM_CONSOLE\");\n"
      "    }\n"
      "    // .exe portable : le lanceur extrait le logiciel et transmet le nom du fichier lancé (ex. FabConnect-console.exe).\n"
      "    if let Ok(name) = std::env::var(PORTABLE_APPNAME_RUNTIME_ENV_KEY) {\n"
      "        exe = name.to_lowercase();\n"
      "    }\n"
      "    // Lien d'ouverture de GESTIFAB (<nom>://…) : c'est toujours une connexion sortante, donc la Console.\n"
      "    let link = format!(\"{}://\", crate::get_app_name().to_lowercase());\n"
      "    let by_link = std::env::args().skip(1).any(|a| a.to_lowercase().starts_with(&link));\n"
      "    if exe.contains(\"console\") || by_link {\n"
      "        #[cfg(windows)]\n"
      "        if exe.contains(\"console\") {\n"
      "            fabconnect_register_link(&link);\n"
      "        }\n"
      "        return option_env!(\"FABCONNECT_CUSTOM_CONSOLE\");\n"
      "    }\n"
      "    #[cfg(any(target_os = \"windows\", target_os = \"linux\"))]\n"
      "    if crate::platform::is_installed() {\n"
      "        return option_env!(\"FABCONNECT_CUSTOM_AGENT\");\n"
      "    }\n"
      "    option_env!(\"FABCONNECT_CUSTOM_ASSISTANCE\")\n"
      "}\n\n"
      "/// FabConnect : la Console prend le lien d'ouverture pour l'utilisateur courant (HKCU passe avant l'Agent installé).\n"
      "#[cfg(windows)]\n"
      "fn fabconnect_register_link(link: &str) {\n"
      "    use winreg::{enums::HKEY_CURRENT_USER, RegKey};\n"
      "    let Ok(exe) = std::env::current_exe() else { return };\n"
      "    let scheme = link.trim_end_matches(\"://\");\n"
      "    let sep = char::from(92u8); // barre oblique inverse des chemins du registre\n"
      "    let hkcu = RegKey::predef(HKEY_CURRENT_USER);\n"
      "    if let Ok((key, _)) = hkcu.create_subkey(format!(\"Software{sep}Classes{sep}{scheme}\")) {\n"
      "        let _ = key.set_value(\"\", &format!(\"URL:{scheme}\"));\n"
      "        let _ = key.set_value(\"URL Protocol\", &\"\");\n"
      "        if let Ok((cmd, _)) = key.create_subkey(format!(\"shell{sep}open{sep}command\")) {\n"
      "            let _ = cmd.set_value(\"\", &format!(\"\\\"{}\\\" \\\"%1\\\"\", exe.display()));\n"
      "        }\n"
      "    }\n"
      "}\n\\g<1>", "choix de la variante au lancement")

# 3. Couleurs
primary, action = BRAND.get("color_primary", "#1F3554"), BRAND.get("color_action", "#C2570C")
c = action.lstrip("#").upper()
patch("flutter/lib/common.dart", r"static const Color accent = Color\(0x[0-9A-Fa-f]{8}\);", f"static const Color accent = Color({hex_argb(action)});", "couleur d'accent")
patch("flutter/lib/common.dart", r"static const Color accent50 = Color\(0x[0-9A-Fa-f]{8}\);", f"static const Color accent50 = Color(0x77{c});", "couleur d'accent 50 %")
patch("flutter/lib/common.dart", r"static const Color accent80 = Color\(0x[0-9A-Fa-f]{8}\);", f"static const Color accent80 = Color(0xAA{c});", "couleur d'accent 80 %")
patch("flutter/lib/common.dart", r"static const Color button = Color\(0x[0-9A-Fa-f]{8}\);", f"static const Color button = Color({hex_argb(action)});", "couleur des boutons")
patch("flutter/lib/common.dart", r"static const Color idColor = Color\(0x[0-9A-Fa-f]{8}\);", f"static const Color idColor = Color({hex_argb(primary)});", "couleur du numéro")

# 4. Icônes
logo = BRAND.get("logo")
if logo:
    try:
        from PIL import Image
    except ImportError:
        sys.exit("ÉCHEC : Pillow manquant (pip install pillow).")
    src = Image.open(pathlib.Path(sys.argv[2]).parent / logo).convert("RGBA")
    side = max(src.size)
    square = Image.new("RGBA", (side, side), (0, 0, 0, 0))
    square.paste(src, ((side - src.width) // 2, (side - src.height) // 2))
    count = 0
    for p in list(ROOT.glob("res/*.png")) + list(ROOT.glob("flutter/assets/*.png")) + list(ROOT.glob("flutter/android/app/src/main/res/mipmap-*/*.png")) + list(ROOT.glob("flutter/linux/**/*.png")):
        if not re.search(r"(icon|logo|\d+x\d+|ic_launcher)", p.name) or "tray" in p.name and "mac" in p.name:
            continue
        try:
            w, h = Image.open(p).size
        except Exception:
            continue
        square.resize((w, h), Image.LANCZOS).save(p)
        count += 1
    for p in list(ROOT.glob("res/*.ico")) + list(ROOT.glob("flutter/windows/runner/resources/*.ico")):
        square.save(p, sizes=[(16, 16), (24, 24), (32, 32), (48, 48), (64, 64), (128, 128), (256, 256)])
        count += 1
    for p in list(ROOT.glob("res/*.svg")) + list(ROOT.glob("flutter/assets/*.svg")):
        if re.search(r"(logo|icon)", p.name):
            # Logo vectoriel RustDesk remplacé par le PNG intégré (aucune trace de la marque RustDesk).
            import base64, io
            buf = io.BytesIO(); square.resize((256, 256), Image.LANCZOS).save(buf, "PNG")
            p.write_text(f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 256 256"><image width="256" height="256" href="data:image/png;base64,{base64.b64encode(buf.getvalue()).decode()}"/></svg>', encoding="utf-8")
            count += 1
    icns = ROOT / "flutter/macos/Runner/AppIcon.icns"
    if icns.is_file():
        square.resize((1024, 1024), Image.LANCZOS).save(icns, format="ICNS")
        count += 1
    done.append(f"icônes remplacées ({count} fichiers)")

# 5. Application Mac (toujours la Console) : nom de l'application, identifiant et lien d'ouverture <nom>://
bundle_id = f"ca.gestifab.{name.lower()}"
patch("flutter/macos/Runner/Configs/AppInfo.xcconfig", r"(?m)^PRODUCT_NAME = .*$", f"PRODUCT_NAME = {name}", "nom de l'application Mac")
patch("flutter/macos/Runner/Configs/AppInfo.xcconfig", r"(?m)^PRODUCT_BUNDLE_IDENTIFIER = .*$", f"PRODUCT_BUNDLE_IDENTIFIER = {bundle_id}", "identifiant Mac (réglage)")
patch("flutter/macos/Runner.xcodeproj/project.pbxproj", r"PRODUCT_BUNDLE_IDENTIFIER = com\.carriez\.rustdesk;", f"PRODUCT_BUNDLE_IDENTIFIER = {bundle_id};", "identifiant Mac (projet)")
patch("flutter/macos/Runner.xcodeproj/project.pbxproj", r"\bRustDesk\.app\b", f"{name}.app", "nom du paquet Mac (projet)")
patch("flutter/macos/Runner/Info.plist", r"(<key>CFBundleURLName</key>\s*<string>)com\.carriez\.rustdesk(</string>)", rf"\g<1>{bundle_id}\g<2>", "nom du lien d'ouverture Mac")
patch("flutter/macos/Runner/Info.plist", r"(<key>CFBundleURLSchemes</key>\s*<array>\s*<string>)rustdesk(</string>)", rf"\g<1>{name.lower()}\g<2>", "lien d'ouverture Mac")
# build.py copie le service dans l'application construite par Xcode, dont le nom suit PRODUCT_NAME.
patch("build.py", r"Release/RustDesk\.app/Contents/MacOS/", f"Release/{name}.app/Contents/MacOS/", "chemin de l'application Mac (build.py)")

print(f"Marque « {name} » appliquée à {ROOT}")
for d in done:
    print("  OK    " + d)
for f in failed:
    print("  ÉCHEC " + f)
if failed:
    sys.exit("La version de RustDesk a changé : adaptez les motifs ci-dessus avant de fabriquer.")
