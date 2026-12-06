"""Génère locale/fr/LC_MESSAGES/{django,djangojs}.po(.mo) : retraduit toutes les
chaînes françaises de Wagtail qui affichent le mot « Wagtail » dans l'admin.

À relancer après une mise à jour de Wagtail :
    .venv\\Scripts\\python scripts\\brand_admin_translations.py
(msgfmt est requis : il est fourni avec Git for Windows / Git Bash.)
"""
import re
import shutil
import subprocess
import sys
from pathlib import Path

import wagtail

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "locale" / "fr" / "LC_MESSAGES"
WAGTAIL_DIR = Path(wagtail.__file__).parent

# Remplacements soignés (appliqués dans l'ordre, sur la traduction française).
PHRASES = [
    ("Administration Wagtail", "Administration ASM"),
    ("l'administration Wagtail", "l'administration"),
    ("l’administration de Wagtail", "l’administration"),
    ("l'administration de Wagtail", "l'administration"),
    ("Aller sur l’administration", "Aller à l’administration"),
    ("pour utiliser Wagtail", "pour utiliser l'administration"),
    ("installation de Wagtail", "installation"),
    ("Guide de l'éditeur pour Wagtail %(current_version)s", "Guide de l'éditeur"),
    ("guide du rédacteur Wagtail", "guide du rédacteur"),
    ("Mise à jour Wagtail disponible", "Mise à jour disponible"),
    ("Il y a du nouveau avec Wagtail %(version)s", "Il y a du nouveau"),
    ("Ce qui est nouveau avec Wagtail %(version)s", "Nouveautés"),
    ("actions rapides Wagtail", "actions rapides"),
    ("spécifiques à Wagtail", "spécifiques à l'administration"),
    ("groupes Wagtails", "groupes"),
    ("Noyau de Wagtail", "Noyau"),
    ("Plan des sites Wagtail", "Plan du site"),
    ("Bloc « tableau » Wagtail", "Bloc « tableau »"),
]


def generic(text):
    text = re.sub(r"\s+Wagtails?\b", "", text)          # « Images Wagtail » → « Images »
    text = re.sub(r"\bWagtails?\s+", "", text)          # « Wagtail API v2 » → « API v2 »
    return text.replace("Wagtail", "l'administration")


def rebrand(text):
    for old, new in PHRASES:
        text = text.replace(old, new)
    return generic(text) if "Wagtail" in text else text


def unquote(block):
    return "".join(re.findall(r'"((?:[^"\\]|\\.)*)"', block))


def quote(text):
    return '"' + text + '"'


ENTRY_RE = re.compile(
    r'(?P<ctx>msgctxt "(?:[^"\\]|\\.)*"\n(?:"(?:[^"\\]|\\.)*"\n)*)?'
    r'msgid (?P<id>"(?:[^"\\]|\\.)*"\n(?:"(?:[^"\\]|\\.)*"\n)*)'
    r'(?:msgid_plural (?P<plural>"(?:[^"\\]|\\.)*"\n(?:"(?:[^"\\]|\\.)*"\n)*))?'
    r'(?P<strs>(?:msgstr(?:\[\d+\])? "(?:[^"\\]|\\.)*"\n(?:"(?:[^"\\]|\\.)*"\n)*)+)'
)


def collect(domain):
    entries = {}
    for po in sorted(WAGTAIL_DIR.rglob(f"locale/fr/LC_MESSAGES/{domain}.po")):
        content = po.read_text(encoding="utf-8") + "\n"
        for m in ENTRY_RE.finditer(content):
            msgid = unquote(m["id"])
            if not msgid:
                continue  # en-tête du fichier
            strs = re.findall(r'(msgstr(?:\[\d+\])?) ((?:"(?:[^"\\]|\\.)*"\n?)+)', m["strs"])
            values = [(k, unquote(v)) for k, v in strs]
            if not any("Wagtail" in v for _, v in values):
                continue
            key = (unquote(m["ctx"] or ""), msgid)
            lines = []
            if m["ctx"]:
                lines.append(m["ctx"].rstrip("\n"))
            lines.append("msgid " + quote(msgid))
            if m["plural"]:
                lines.append("msgid_plural " + quote(unquote(m["plural"])))
            for k, v in values:
                lines.append(f"{k} " + quote(rebrand(v)))
            entries[key] = "\n".join(lines)
    return entries


HEADER = '''# Traductions ASM : retire la marque « Wagtail » de l'administration.
# Fichier généré par scripts/brand_admin_translations.py : ne pas modifier à la main.
msgid ""
msgstr ""
"Content-Type: text/plain; charset=UTF-8\\n"
"Language: fr\\n"
"Plural-Forms: nplurals=2; plural=(n > 1);\\n"
'''


def main():
    msgfmt = shutil.which("msgfmt") or r"C:\Program Files\Git\usr\bin\msgfmt.exe"
    OUT.mkdir(parents=True, exist_ok=True)
    for domain in ("django", "djangojs"):
        entries = collect(domain)
        po = OUT / f"{domain}.po"
        po.write_text(HEADER + "\n" + "\n\n".join(entries.values()) + "\n", encoding="utf-8")
        subprocess.run([msgfmt, "--check-format", "-o", str(po.with_suffix(".mo")), str(po)], check=True)
        print(f"{domain}: {len(entries)} chaînes retraduites -> {po.relative_to(ROOT)}")


if __name__ == "__main__":
    sys.exit(main())
