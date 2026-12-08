"""Remplace tout le contenu de la base par celui d'un export `dumpdata` complet.

À utiliser pour transférer le site d'une base à une autre (ex. SQLite -> PostgreSQL) :

    # sur la base d'origine
    python manage.py dumpdata -e sessions -e wagtailsearch -o contenu.json
    # sur la nouvelle base (après `migrate`)
    python manage.py load_content contenu.json --yes

La base de destination est entièrement vidée (y compris types de contenu et permissions),
puis rechargée avec les mêmes identifiants que l'origine : la copie est exacte.
"""
import json
import tempfile
from pathlib import Path

from django.contrib.contenttypes.models import ContentType
from django.core.management import call_command
from django.core.management.base import BaseCommand, CommandError
from django.db import connection, transaction


class Command(BaseCommand):
    help = "Vide la base puis charge un export complet (copie exacte d'une autre base)."

    def add_arguments(self, parser):
        parser.add_argument("fixture", help="Fichier JSON produit par dumpdata")
        parser.add_argument("--yes", action="store_true", help="Confirme l'effacement de la base de destination")

    def handle(self, fixture, yes, **options):
        if not yes:
            raise CommandError(
                f"Cette commande EFFACE la base « {connection.settings_dict['NAME']} ». Relancez avec --yes."
            )
        # L'index de recherche est ignoré (propre à chaque moteur : la table plein texte de SQLite
        # n'existe pas sous PostgreSQL) et reconstruit après le chargement.
        objects = [
            o for o in json.loads(Path(fixture).read_text(encoding="utf-8"))
            if not o["model"].startswith("wagtailsearch.")
        ]
        # Les types de contenu doivent être chargés seuls et en premier : dès qu'une page est lue,
        # Wagtail cherche son type de contenu et le crée s'il manque, avec un autre identifiant.
        content_types = [o for o in objects if o["model"] == "contenttypes.contenttype"]
        others = [o for o in objects if o["model"] != "contenttypes.contenttype"]

        with tempfile.TemporaryDirectory() as tmp:
            ct_file, rest_file = Path(tmp) / "types.json", Path(tmp) / "contenu.json"
            ct_file.write_text(json.dumps(content_types), encoding="utf-8")
            rest_file.write_text(json.dumps(others), encoding="utf-8")
            with transaction.atomic():
                call_command("flush", interactive=False, inhibit_post_migrate=True, verbosity=0)
                ContentType.objects.clear_cache()
                call_command("loaddata", str(ct_file))
                call_command("loaddata", str(rest_file))

        call_command("update_index")
        call_command("rebuild_references_index")
        self.stdout.write(self.style.SUCCESS("Contenu chargé."))
