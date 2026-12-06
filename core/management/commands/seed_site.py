"""Importe dans Wagtail tout le contenu de l'ancien site statique :
photos, paramètres du site, pages, actualités, projets, publications, zones.

    python manage.py seed_site            # ne fait rien si le site existe déjà
    python manage.py seed_site --reset    # supprime et recrée tout le contenu
"""
import datetime
import json
from pathlib import Path

from django.conf import settings
from django.core.files.images import ImageFile
from django.core.management.base import BaseCommand
from django.db import transaction
from wagtail.images import get_image_model
from wagtail.models import Collection, Page, Site

from core.models import (
    ArticleIndexPage, ArticlePage, ContentPage, FormField, FormPage, HomePage,
    Project, Publication, SiteSettings, Zone,
)

Image = get_image_model()
IMG_DIR = Path(settings.BASE_DIR) / "assets" / "img"

IMAGE_TITLES = {
    "hero-kivu-children.jpg": "Enfants souriants au bord du lac Kivu",
    "relief-camp.jpg": "Camp de déplacés en périphérie de Goma",
    "relief-distribution.jpg": "Distribution de vivres",
    "relief-child.jpg": "Fillette tenant une ration alimentaire d'urgence",
    "relief-clinic.jpg": "Distribution de rations d'urgence à Goma",
    "relief-idps.jpg": "Déplacés abrités à Kiwanja",
    "education-classroom.jpg": "Écolier au tableau",
    "education-garden.jpg": "Élèves au potager scolaire",
    "mhpss-care.jpg": "Équipe d'accompagnantes psychosociales",
    "mhpss-elder.jpg": "Femme âgée sur une route rurale",
    "leadership-women.jpg": "Femmes leaders réunies sous une tente",
    "leadership-community.jpg": "Communauté réunie dans un champ-école",
    "socio-tailor.jpg": "Jeune homme apprenant la couture",
    "socio-oranges.jpg": "Commerçantes vendant des oranges",
    "socio-market.jpg": "Étal de bananes au marché",
    "socio-greens.jpg": "Femmes vendant des légumes",
    "landscape-kivu.jpg": "Village du Nord-Kivu",
    "landscape-bukavu.jpg": "Bukavu au lever du soleil",
    "story-hoop.jpg": "Garçon jouant au cerceau",
}


# ------------------------------------------------------------------ helpers
def L(label="", page=None, url="", anchor="", style="primary", icon=""):
    return {"label": label, "page": page.pk if page else None, "url": url, "anchor": anchor,
            "style": style, "icon": icon}


def NOLINK():
    return L()


def layout(bg="white", spacing="normal", anchor=""):
    return {"anchor": anchor, "background": bg, "spacing": spacing}


def head(eyebrow="", title="", text="", button=None):
    return {"eyebrow": eyebrow, "title": title, "text": text, "button": button or NOLINK()}


def stat(number, label, suffix="", prefix=""):
    return {"number": number, "prefix": prefix, "suffix": suffix, "label": label}


def B(block_type, value):
    return {"type": block_type, "value": value}


class Command(BaseCommand):
    help = "Importe le contenu de l'ancien site statique dans Wagtail."

    def add_arguments(self, parser):
        parser.add_argument("--reset", action="store_true", help="Supprime puis recrée tout le contenu.")

    @transaction.atomic
    def handle(self, *args, **options):
        if HomePage.objects.exists():
            if not options["reset"]:
                self.stdout.write(self.style.WARNING("Le site existe déjà (utilisez --reset pour tout recréer)."))
                return
            self.stdout.write("Suppression du contenu existant…")
            for home in HomePage.objects.all():
                Site.objects.filter(root_page=home).update(root_page=Page.objects.get(depth=1))
                home.delete()
            Project.objects.all().delete()
            Publication.objects.all().delete()
            Zone.objects.all().delete()

        self.img = self.import_images()
        self.create_pages()
        self.create_articles()
        self.create_snippets()
        self.fill_bodies()
        self.fill_settings()
        self.stdout.write(self.style.SUCCESS("Contenu importé."))

    # -------------------------------------------------------------- images
    def import_images(self):
        credits = json.loads((IMG_DIR / "credits.json").read_text(encoding="utf-8"))
        root = Collection.get_first_root_node()
        coll = Collection.objects.filter(name="Photos ASM").first() or root.add_child(name="Photos ASM")
        out = {}
        for path in sorted(IMG_DIR.glob("*.jpg")):
            title = IMAGE_TITLES.get(path.name, path.stem)
            image = Image.objects.filter(title=title).first()
            if not image:
                with path.open("rb") as fh:
                    image = Image(title=title, collection=coll)
                    image.file = ImageFile(fh, name=path.name)
                    image.save()
                c = credits.get(path.name)
                if c:
                    image.tags.add(c["license"])
            out[path.stem] = image.pk
        self.stdout.write(f"{len(out)} photos importées.")
        return out

    # -------------------------------------------------------------- arbre
    def create_pages(self):
        root = Page.objects.get(depth=1)
        welcome = Page.objects.filter(depth=2, slug="home").exclude(content_type__model="homepage").first()

        home = HomePage(title="Accueil", slug="accueil",
                        seo_title="Africa Services Mission — Restaurer les vies et transformer les communautés",
                        search_description="Africa Services Mission (ASM) est une organisation internationale à base de foi chrétienne intervenant en RD Congo : aide d'urgence, santé mentale et soutien psychosocial, développement socio-économique et éducation.")
        root.add_child(instance=home)
        site = Site.objects.filter(is_default_site=True).first()
        if site:
            site.root_page = home
            site.site_name = "Africa Services Mission"
            site.save()
        else:
            Site.objects.create(hostname="localhost", port=80, root_page=home, is_default_site=True,
                                site_name="Africa Services Mission")
        if welcome:
            welcome.delete()

        def add(cls, title, slug, menu, desc="", **kw):
            p = cls(title=title, slug=slug, show_in_menus=menu, search_description=desc, **kw)
            home.add_child(instance=p)
            return p

        self.home = home
        self.about = add(ContentPage, "À propos", "a-propos", True,
                         "Vision, mission, objectifs, valeurs et approche d'intervention d'Africa Services Mission (ASM).")
        self.whatwedo = add(ContentPage, "Ce que nous faisons", "ce-que-nous-faisons", True,
                            "Les cinq domaines d'intervention d'Africa Services Mission : aide d'urgence, santé mentale et soutien psychosocial, leadership et discipolat, développement socio-économique, éducation.")
        self.projects = add(ContentPage, "Nos projets", "projets", True,
                            "Projets en cours, achevés et planifiés d'Africa Services Mission, bénéficiaires et zones d'intervention en RD Congo.")
        self.news = add(ArticleIndexPage, "Actualités", "actualites", True,
                        "Actualités, événements, formations et témoignages d'Africa Services Mission.")
        self.pubs = add(ContentPage, "Publications", "publications", True,
                        "Rapports annuels, études, notes de plaidoyer et guides de formation d'Africa Services Mission.")
        self.contact = add(FormPage, "Contact", "contact", True,
                           "Contactez Africa Services Mission : coordonnées, formulaire, localisation et questions fréquentes.",
                           layout="side", form_anchor="formulaire", form_title="Envoyez-nous un message",
                           form_intro="Les champs marqués * sont obligatoires.",
                           consent_text="J'accepte que mes données soient utilisées pour répondre à ma demande.",
                           submit_label="Envoyer le message",
                           thank_you_text="Merci ! Votre message a bien été envoyé. Nous vous répondrons rapidement.",
                           subject="Nouveau message depuis le site")
        self.donate = add(ContentPage, "Faire un don", "faire-un-don", False,
                          "Faites un don à Africa Services Mission : secourir une famille, accompagner un survivant, scolariser un enfant.")
        self.involve = add(FormPage, "S'impliquer", "s-impliquer", False,
                           "Bénévolat, prière, partenariat d'église ou institutionnel : les façons de s'impliquer avec Africa Services Mission.",
                           layout="center", form_anchor="formulaire", form_eyebrow="Formulaire d'engagement",
                           form_title="Je veux m'impliquer", form_intro="",
                           consent_text="J'accepte d'être recontacté(e) par Africa Services Mission.",
                           submit_label="Envoyer",
                           thank_you_text="Merci pour votre engagement ! Nous vous recontactons très vite.",
                           subject="Nouvelle demande d'engagement")
        self.credits = add(ContentPage, "Crédits photos", "credits", False,
                           "Crédits et licences des photographies utilisées sur le site.")

        def fields(page, rows):
            for i, (label, ftype, required, choices) in enumerate(rows):
                FormField.objects.create(page=page, sort_order=i, label=label, field_type=ftype,
                                         required=required, choices=choices)

        fields(self.contact, [
            ("Nom complet", "singleline", True, ""),
            ("E-mail", "email", True, ""),
            ("Téléphone", "singleline", False, ""),
            ("Objet", "dropdown", True,
             "Information générale\nPartenariat\nBénévolat\nDon / reçu fiscal\nPresse & médias"),
            ("Message", "multiline", True, ""),
        ])
        fields(self.involve, [
            ("Nom complet", "singleline", True, ""),
            ("E-mail", "email", True, ""),
            ("Pays / ville", "singleline", False, ""),
            ("Je souhaite…", "dropdown", True,
             "Devenir bénévole\nRecevoir les sujets de prière\nEngager mon église\nDevenir ambassadeur\nPartenariat institutionnel"),
            ("Compétences / message", "multiline", False, ""),
        ])

    def create_articles(self):
        i = self.img
        rows = [
            ("1 200 ménages déplacés reçoivent des vivres à Minova", "minova-distribution-vivres",
             datetime.date(2026, 10, 28), "terrain", "Activité de terrain", True, "Sud-Kivu", "relief-distribution",
             "En partenariat avec cinq églises locales, nos équipes ont distribué riz, haricots, huile et sel à des familles arrivées ces dernières semaines."),
            ("Afflux de déplacés au nord de Goma : ASM renforce sa réponse d'urgence", "afflux-deplaces-goma",
             datetime.date(2026, 10, 21), "terrain", "Communiqué", False, "Nord-Kivu", "relief-camp", ""),
            ("45 pasteurs et leaders formés au leadership serviteur", "45-pasteurs-formes",
             datetime.date(2026, 10, 14), "events", "Formation", False, "Bukavu", "leadership-women", ""),
            ("Journée mondiale de la santé mentale : des groupes de parole dans 12 églises", "journee-sante-mentale",
             datetime.date(2026, 10, 10), "events", "Événement", False, "Sud-Kivu", "mhpss-care", ""),
            ("Rentrée scolaire : 800 kits remis aux enfants déplacés de Beni", "rentree-scolaire-beni",
             datetime.date(2026, 9, 8), "terrain", "Activité de terrain", True, "Nord-Kivu", "education-garden", ""),
            ("Uvira : lancement de 15 groupes d'épargne de femmes", "uvira-groupes-epargne",
             datetime.date(2026, 8, 22), "terrain", "Activité de terrain", True, "Sud-Kivu", "socio-greens", ""),
            ("Champ-école paysan : 120 agriculteurs formés aux semences améliorées", "champ-ecole-paysan",
             datetime.date(2026, 8, 3), "events", "Formation", False, "Nord-Kivu", "leadership-community", ""),
        ]
        self.articles = {}
        for title, slug, date, cat, label, orange, place, img, summary in rows:
            a = ArticlePage(title=title, slug=slug, date=date, category=cat, label=label, label_orange=orange,
                            place=place, image_id=i[img], summary=summary,
                            body=f"<p>{summary}</p>" if summary else "")
            self.news.add_child(instance=a)
            self.articles[slug] = a

    # -------------------------------------------------------------- fragments
    def create_snippets(self):
        i = self.img
        d, p, n, a = self.donate, self.pubs, self.news, self.articles
        rows = [
            ("Kits essentiels pour les familles déplacées", "relief-camp", "Camp de déplacés en périphérie de Goma",
             "Aide d'urgence", "ongoing", "Goma, Nord-Kivu", "2026",
             "Abris, vivres, kits d'hygiène et articles ménagers pour 2 500 ménages dans les sites de déplacement.",
             "Abris, vivres, kits d'hygiène et articles ménagers pour les familles arrivées dans les sites de déplacement.",
             36000, 50000, "12 500 pers.", "Soutenir", d),
            ("Cercles de guérison pour survivantes", "mhpss-care", "Accompagnantes psychosociales",
             "Santé mentale", "ongoing", "Bukavu, Sud-Kivu", "2025–2027",
             "Groupes de parole, counseling et accompagnement psycho-spirituel pour les femmes affectées par les violences.",
             "Écoute, groupes de parole et accompagnement psycho-spirituel pour les femmes affectées par les violences.",
             14400, 30000, "900 pers.", "Soutenir", d),
            ("Mamans entrepreneures : épargne et petits commerces", "socio-oranges", "Commerçantes vendant des oranges",
             "Socio-économique", "ongoing", "Uvira, Sud-Kivu", "2026–2027",
             "Groupes d'épargne, formation en gestion et kits de démarrage pour 300 femmes chefs de ménage.", "",
             10500, 30000, "300 femmes", "Soutenir", d),
            ("Retour à l'école pour 800 enfants déplacés", "education-classroom", "Un écolier au tableau",
             "Éducation", "done", "Beni, Nord-Kivu", "2024–2025",
             "Frais scolaires, fournitures et classes de rattrapage ; 92 % des enfants ont terminé l'année scolaire.",
             "Frais scolaires, fournitures et classes de rattrapage pour les enfants dont la scolarité a été interrompue.",
             24000, 24000, "800 enfants", "Rapport", p),
            ("Réponse alimentaire d'urgence", "relief-distribution", "Distribution de vivres",
             "Aide d'urgence", "done", "Minova, Sud-Kivu", "2025",
             "Vivres pour 1 200 ménages déplacés pendant trois mois, en partenariat avec les églises locales.", "",
             65000, 65000, "7 200 pers.", "Rapport", p),
            ("École de leadership serviteur — promotion 2025", "leadership-women", "Femmes leaders en formation",
             "Leadership", "done", "Bukavu, Sud-Kivu", "2025",
             "Neuf mois de formation et de mentorat pour 45 pasteurs, femmes leaders et responsables de jeunesse.", "",
             18000, 18000, "45 leaders", "Lire", n),
            ("Centre de métiers pour jeunes déplacés", "socio-tailor", "Formation en couture",
             "Formation professionnelle", "planned", "Goma, Nord-Kivu", "2027",
             "Couture, menuiserie, électricité et informatique pour 200 jeunes par an, avec kit d'installation.", "",
             6000, 75000, "200 jeunes/an", "Soutenir", d),
            ("Écoles sûres et potagers scolaires", "education-garden", "Élèves au potager scolaire",
             "Éducation", "planned", "Bunia, Ituri", "2027",
             "Réhabilitation de trois écoles, formation des enseignants et cantines alimentées par des potagers.", "",
             9000, 60000, "1 500 élèves", "Soutenir", d),
            ("Aidants communautaires en santé mentale", "mhpss-elder", "Une femme âgée sur une route rurale",
             "Santé mentale", "planned", "Kindu, Maniema", "2027",
             "Former 60 aidants issus des églises pour offrir une première écoute dans les villages isolés.", "",
             5000, 25000, "60 aidants", "Soutenir", d),
        ]
        self.project_objs = []
        for k, (title, img, alt, dom, st, loc, per, summ, hsumm, raised, goal, ben, btn, page) in enumerate(rows):
            self.project_objs.append(Project.objects.create(
                title=title, image_id=i[img], image_alt=alt, domain=dom, status=st, location=loc, period=per,
                summary=summ, home_summary=hsumm, raised=raised, goal=goal, beneficiaries=ben,
                button_label=btn, button_page=page, sort_order=k,
            ))
        pubs = [
            ("Rapport annuel 2025 — résumé", "Réalisations, chiffres clés, finances et perspectives de l'année.",
             "report", "Rapport annuel", "ASM", "Rapport annuel 2025", "PDF · 2,4 Mo"),
            ("Rapport annuel 2024 — résumé", "Une année de réponse d'urgence et de relèvement au Nord et au Sud-Kivu.",
             "report", "Rapport annuel", "ASM", "Rapport annuel 2024", "PDF · 2,1 Mo"),
            ("Santé mentale des personnes déplacées autour de Goma", "Évaluation des besoins psychosociaux dans quatre sites de déplacement.",
             "study", "Étude", "ÉTUDE", "Santé mentale des déplacés", "PDF · 3,8 Mo"),
            ("Le rôle des églises locales dans la résilience communautaire", "Recherche qualitative menée dans 20 communautés du Sud-Kivu.",
             "study", "Recherche", "RECHERCHE", "Églises & résilience", "PDF · 1,9 Mo"),
            ("Garantir l'éducation des enfants déplacés", "Recommandations aux autorités et aux bailleurs pour la continuité scolaire.",
             "advocacy", "Note de plaidoyer", "PLAIDOYER", "Éducation en crise", "PDF · 0,8 Mo"),
            ("Protéger les femmes et les filles dans les sites de déplacés", "Constats de terrain et appel à l'action.",
             "advocacy", "Note de plaidoyer", "PLAIDOYER", "Protection des femmes", "PDF · 0,7 Mo"),
            ("Guide du leadership serviteur", "Manuel de formation en 12 modules pour pasteurs et leaders communautaires.",
             "guide", "Guide de formation", "GUIDE", "Leadership serviteur", "PDF · 4,2 Mo"),
            ("Premiers secours psychologiques en communauté", "Guide pratique pour les aidants communautaires et les églises.",
             "guide", "Guide de formation", "GUIDE", "Premiers secours psychologiques", "PDF · 2,6 Mo"),
        ]
        for k, (title, summ, cat, typ, small, cover, info) in enumerate(pubs):
            Publication.objects.create(title=title, summary=summ, category=cat, type_label=typ,
                                       cover_small=small, cover_title=cover, file_info=info, sort_order=k)
        zones = [
            ("Nord-Kivu", "Goma, Beni, Rutshuru", "-1.6792", "29.2228", "21 000", "Urgence · SPS · Éducation"),
            ("Sud-Kivu", "Bukavu, Uvira, Minova", "-2.5083", "28.8608", "15 500", "SPS · Leadership · Moyens de subsistance"),
            ("Ituri", "Bunia", "1.5594", "30.2522", "4 800", "Urgence · Éducation"),
            ("Maniema", "Kindu", "-2.9437", "25.9224", "1 900", "Développement socio-économique"),
        ]
        for k, (name, cities, lat, lng, ppl, focus) in enumerate(zones):
            Zone.objects.create(name=name, cities=cities, latitude=lat, longitude=lng, beneficiaries=ppl,
                                focus=focus, sort_order=k)

    # -------------------------------------------------------------- contenus
    def save(self, page, **streams):
        for name, value in streams.items():
            setattr(page, name, value)
        page.save_revision().publish()

    def fill_bodies(self):
        i = self.img
        about, wwd, projects, news, pubs = self.about, self.whatwedo, self.projects, self.news, self.pubs
        contact, donate, involve = self.contact, self.donate, self.involve
        cta_default = [L("Faire un don", donate, icon="heart"), L("S'impliquer", involve, style="ghost")]

        def cta(img, eyebrow, title, text, buttons, spacing="no-top"):
            return B("cta", {"image": i[img], "eyebrow": eyebrow, "title": title, "text": text,
                             "buttons": buttons, "layout": layout(spacing=spacing)})

        def page_hero(img, eyebrow, lines, intro, compact=False):
            return B("page_hero", {"image": i[img], "image_alt": "", "eyebrow": eyebrow,
                                   "title_lines": [{"text": t, "orange": o} for t, o in lines],
                                   "intro": intro, "compact": compact})

        def newsletter(title, text, spacing="no-top"):
            return B("newsletter", {"title": title, "text": text, "button_label": "S'abonner",
                                    "success_message": "Merci ! Votre inscription est bien prise en compte.",
                                    "layout": layout(spacing=spacing)})

        quote_furaha = {
            "image": i["relief-child"], "image_alt": "Une fillette tient une ration alimentaire d'urgence",
            "quote": "Quand tout s'est effondré, ils ne nous ont pas seulement donné de la nourriture. Ils nous ont rendu la dignité et le courage de recommencer.",
            "author": "Maman Furaha", "role": "bénéficiaire, site de déplacés de Bulengo",
        }
        vm_items = lambda prefix: [  # noqa: E731
            {"icon": "eye", "title": f"{prefix}vision".strip().capitalize() if prefix else "Vision",
             "text": "Voir des hommes et des femmes restaurés, fortifiés dans leur foi, résilients, pleins de ressources, transformant leur communauté immédiate, témoins de l'amour du Christ.",
             "link": NOLINK(), "anchor": ""},
            {"icon": "compass", "title": f"{prefix}mission".strip().capitalize() if prefix else "Mission",
             "text": "Manifester l'amour du Christ en accompagnant les communautés chrétiennes vulnérables et leurs communautés immédiates vers la guérison, la résilience et un développement durable.",
             "link": NOLINK(), "anchor": ""},
            {"icon": "sunrise", "title": f"{prefix}engagement".strip().capitalize() if prefix else "Engagement",
             "text": "Restaurer l'espérance, renforcer les capacités locales et créer des conditions favorables à une vie épanouie spirituellement, socialement et économiquement.",
             "link": NOLINK(), "anchor": ""},
        ]
        arts = self.articles

        # ---------------- Accueil
        domains = [
            ("01", "siren", "Relief", "Aide d'urgence", "Assistance humanitaire aux déplacés internes et personnes vulnérables pour leurs besoins immédiats.", "urgence"),
            ("02", "heart-handshake", "MHPSS", "Santé mentale & soutien psychosocial", "Bien-être mental, émotionnel et social des personnes affectées par les crises et la violence.", "sante-mentale"),
            ("03", "users", "Leadership", "Leadership & discipolat", "Former des leaders chrétiens intègres et visionnaires, au style de leadership serviteur.", "leadership"),
            ("04", "sprout", "Livelihoods", "Développement socio-économique", "Relèvement communautaire, moyens de subsistance et formation professionnelle.", "developpement"),
            ("05", "graduation-cap", "Education", "Éducation", "Garantir aux enfants affectés par les crises l'accès à un apprentissage sûr et de qualité.", "education"),
        ]
        self.save(self.home, body=[
            B("home_hero", {
                "eyebrow": "Restoring Lives · Transforming Communities",
                "title_before": "Restaurer les vies et", "title_accent": "transformer", "title_after": "les communautés",
                "text": "Organisation internationale à base de foi chrétienne, nous accompagnons les communautés vulnérables vers la guérison, la résilience et un développement durable.",
                "buttons": [L("Faire un don", donate, style="light", icon="arrow-right"),
                            L("Ce que nous faisons", wwd, style="ghost")],
                "image": i["hero-kivu-children"], "image_alt": "Trois enfants souriants au bord du lac Kivu",
                "badge_icon": "hand-heart", "badge_title": "Témoins de l'amour du Christ",
                "badge_subtitle": "au cœur des communautés",
                "quote": "Nous savons que vous voulez savoir comment votre don est utilisé. C'est pourquoi nous rendons compte de chaque action : familles secourues, enfants scolarisés, survivants accompagnés, leaders formés.",
                "stats": [stat(48000, "Personnes atteintes", "+"), stat(4, "Provinces d'intervention"),
                          stat(35, "Projets réalisés", "+")],
            }),
            B("domains_grid", {
                "head": head("Nos domaines d'intervention", "Ce que nous faisons",
                             "Cinq piliers complémentaires pour répondre à l'urgence, soigner les blessures invisibles et bâtir des communautés autonomes."),
                "items": [{"number": n, "icon": ic, "small": sm, "title": t, "text": tx,
                           "link": L("En savoir plus", wwd, anchor=anc)} for n, ic, sm, t, tx, anc in domains],
                "layout": layout(),
            }),
            B("split", {
                "image": i["leadership-community"], "image_alt": "Membres d'une communauté réunis dans un champ-école au Kivu",
                "reverse": False, "float_title": "", "float_text": "",
                "eyebrow": "Qui sommes-nous", "title": "Manifester l'amour du Christ par des actes concrets",
                "small_title": False,
                "lead": "ASM accompagne les communautés chrétiennes vulnérables et leurs communautés immédiates vers la guérison, la résilience et un développement durable.",
                "text": "",
                "checklist": ["Restaurer l'espérance après les crises et les déplacements",
                              "Renforcer les capacités locales, églises et leaders communautaires",
                              "Créer les conditions d'une vie épanouie spirituellement, socialement et économiquement"],
                "button": L("Découvrir notre vision", about, icon="arrow-right"),
                "layout": layout("cream"),
            }),
            B("projects_grid", {
                "head": head("Projets en cours", "Là où votre soutien agit maintenant",
                             button=L("Tous les projets", projects, style="outline", icon="arrow-right")),
                "projects": [self.project_objs[0].pk, self.project_objs[1].pk, self.project_objs[3].pk],
                "show_filters": False, "card_style": "compact", "limit": None, "layout": layout(),
            }),
            B("icon_cards", {
                "head": head("Notre raison d'être", "Des vies restaurées, des communautés transformées",
                             "Notre action est enracinée dans la foi et tournée vers la dignité de chaque personne."),
                "style": "vm", "items": vm_items(""), "layout": layout("brown"),
            }),
            B("stories", {
                "head": head("Histoires d'impact", "Des visages, des parcours, de l'espérance",
                             button=L("Plus d'histoires", news, anchor="temoignages", style="outline", icon="arrow-right")),
                "image": i["socio-tailor"], "image_alt": "Un jeune homme coud à la machine, entouré d'enfants et d'adultes",
                "kicker": "Témoignage · Formation professionnelle",
                "title_lines": ["Jean-Paul, l'aiguille", "qui a recousu une vie"],
                "text": "Après avoir fui Rutshuru, il a appris la couture grâce à notre programme. Aujourd'hui, il forme à son tour six jeunes de son quartier.",
                "link": L("Lire", news, anchor="temoignages"),
                "small_stories": [
                    {"image": i["story-hoop"], "image_alt": "Un garçon joue avec un cerceau dans une rue de village",
                     "kicker": "Éducation", "title": "Le cerceau de David et le chemin de l'école",
                     "link": L("Lire", news, anchor="temoignages")},
                    {"image": i["socio-oranges"], "image_alt": "Des femmes vendent des oranges au marché",
                     "kicker": "Moyens de subsistance", "title": "Maman Esther, commerçante et mentor",
                     "link": L("Lire", news, anchor="temoignages")},
                    {"image": i["mhpss-elder"], "image_alt": "Une femme âgée s'appuyant sur un bâton sur une route",
                     "kicker": "Santé mentale", "title": "« On m'a écoutée, enfin »",
                     "link": L("Lire", news, anchor="temoignages")},
                ],
                "layout": layout(),
            }),
            B("news_grid", {
                "head": head("Actualités", "Dernières nouvelles du terrain",
                             button=L("Toutes les actualités", news, style="outline", icon="arrow-right")),
                "display": "mosaic", "category": "", "show_filters": False, "limit": 4,
                "layout": layout("cream"),
            }),
            B("quote", dict(quote_furaha, layout=layout(spacing="tight"))),
            cta("landscape-kivu", "Get Involved", "Ensemble, restaurons des vies",
                "Donner, prier, s'engager comme bénévole ou devenir partenaire : chaque geste compte pour transformer une communauté.",
                [L("Faire un don", donate, icon="heart"), L("Devenir bénévole", involve, style="ghost")]),
            newsletter("Rejoignez la communauté d'impact",
                       "Recevez nos nouvelles du terrain et nos sujets de prière, une fois par mois."),
        ])

        # ---------------- À propos
        values = [
            ("cross", "Foi", "Notre action est enracinée dans l'amour du Christ et dans l'espérance qu'il offre à chacun."),
            ("heart", "Compassion", "Nous nous tenons aux côtés des plus vulnérables, avec humilité et sans discrimination."),
            ("shield-check", "Intégrité", "Transparence et redevabilité envers les communautés, les partenaires et les donateurs."),
            ("hand-helping", "Leadership serviteur", "Diriger, c'est servir : nous formons et agissons selon cet exemple."),
            ("sparkles", "Dignité", "Chaque personne est créée à l'image de Dieu ; nous la considérons comme actrice de son relèvement."),
            ("handshake", "Partenariat", "Nous travaillons avec les églises locales, les leaders et les acteurs humanitaires."),
        ]
        steps = [
            ("Écouter & évaluer", "Évaluations participatives des besoins avec les communautés, les églises et les autorités locales."),
            ("Secourir", "Assistance d'urgence rapide et digne : vivres, abris, articles essentiels, protection."),
            ("Restaurer", "Soutien psychosocial et spirituel pour guérir les traumatismes et reconstruire le lien social."),
            ("Autonomiser", "Formation, moyens de subsistance et leadership pour une résilience durable."),
        ]
        self.save(about, body=[
            page_hero("leadership-community", "About Us", [("Une foi qui agit", False), ("au cœur des communautés", False)],
                      "Africa Services Mission (ASM) est une organisation internationale à base de foi chrétienne intervenant dans le relief, la santé mentale et le soutien psychosocial, le développement socio-économique et l'éducation."),
            B("subnav", {"aria_label": "Sections de la page", "links": [
                {"label": "Vision & mission", "anchor": "vision"}, {"label": "Objectifs", "anchor": "objectifs"},
                {"label": "Nos valeurs", "anchor": "valeurs"}, {"label": "Approche d'intervention", "anchor": "approche"}]}),
            B("split", {
                "image": i["hero-kivu-children"], "image_alt": "Enfants souriants au bord du lac Kivu", "reverse": True,
                "float_title": "RD Congo", "float_text": "Est du pays et au-delà",
                "eyebrow": "Qui nous sommes", "title": "Restaurer les vies et transformer les communautés", "small_title": False,
                "lead": "Nous croyons que chaque personne, même au plus fort de la crise, porte en elle une dignité et un potentiel que Dieu veut restaurer.",
                "text": "<p>Nés de l'engagement d'églises et de leaders congolais face aux crises humanitaires répétées dans l'Est de la RD Congo, nous intervenons là où les besoins sont les plus aigus, en alliant réponse d'urgence, accompagnement du cœur et de l'esprit, et relèvement durable.</p>",
                "checklist": [], "button": NOLINK(), "layout": layout(anchor="vision"),
            }),
            B("icon_cards", {"head": head(), "style": "vm", "items": vm_items("Notre "), "layout": layout("brown", "tight")}),
            B("split", {
                "image": i["socio-market"], "image_alt": "Étal de bananes dans un marché animé", "reverse": False,
                "float_title": "", "float_text": "",
                "eyebrow": "Nos objectifs", "title": "Ce que nous voulons accomplir", "small_title": False, "lead": "", "text": "",
                "checklist": [
                    "**Secourir** les personnes déplacées et vulnérables en répondant à leurs besoins immédiats avec dignité.",
                    "**Guérir** les blessures invisibles par la santé mentale et le soutien psychosocial.",
                    "**Former** des leaders chrétiens intègres, responsables et visionnaires.",
                    "**Relever** les familles par l'autonomisation économique et la formation professionnelle.",
                    "**Instruire** les enfants et les jeunes affectés par les crises."],
                "button": L("Nos domaines d'intervention", wwd, icon="arrow-right"),
                "layout": layout(anchor="objectifs"),
            }),
            B("icon_cards", {
                "head": head("Nos valeurs", "Ce qui guide chacune de nos actions",
                             "Nos valeurs découlent de notre foi et façonnent notre manière de servir, de travailler en équipe et de rendre compte."),
                "style": "values",
                "items": [{"icon": ic, "title": t, "text": tx, "link": NOLINK(), "anchor": ""} for ic, t, tx in values],
                "layout": layout("cream", anchor="valeurs"),
            }),
            B("icon_cards", {
                "head": head("Approche d'intervention", "De l'urgence à l'autonomie",
                             "Une approche intégrée, centrée sur la personne et ancrée dans la communauté, qui relie l'aide immédiate au développement durable."),
                "style": "steps",
                "items": [{"icon": "", "title": t, "text": tx, "link": NOLINK(), "anchor": ""} for t, tx in steps],
                "layout": layout(anchor="approche"),
            }),
            B("split", {
                "image": i["education-garden"], "image_alt": "Élèves cultivant un potager scolaire", "reverse": False,
                "float_title": "", "float_text": "", "eyebrow": "", "title": "Nos principes de travail", "small_title": True,
                "lead": "", "text": "",
                "checklist": ["Approche « do no harm » et respect des principes humanitaires",
                              "Participation des bénéficiaires à chaque étape du projet",
                              "Ancrage local à travers les églises et structures communautaires",
                              "Protection des personnes vulnérables, en particulier enfants et femmes",
                              "Suivi, évaluation et redevabilité rigoureux"],
                "button": L("Voir nos projets", projects, style="outline", icon="arrow-right"),
                "layout": layout(spacing="no-top"),
            }),
            cta("landscape-bukavu", "Get Involved", "Rejoignez la mission",
                "Votre don, votre temps ou vos prières peuvent changer une vie.", cta_default),
        ])

        # ---------------- Ce que nous faisons
        dd = [
            ("urgence", "white", False, "01 — RELIEF", "Aide d'urgence", "Emergency Response (Relief)",
             "Soutien aux personnes déplacées internes et vulnérables pour rencontrer leurs besoins immédiats par une assistance humanitaire d'urgence.",
             "Sauver des vies et préserver la dignité des familles touchées par les conflits, les catastrophes et les déplacements.",
             ["Distribution de vivres", "Kits d'hygiène & dignité", "Abris d'urgence", "Articles ménagers essentiels", "Transferts monétaires", "Eau potable"],
             L("Projets d'urgence", projects, icon="arrow-right"), "relief-camp", "Personnes déplacées dans un camp près de Goma",
             "12 500", "ménages assistés en situation d'urgence"),
            ("sante-mentale", "cream", True, "02 — MHPSS", "Santé mentale et soutien psychosocial", "Mental Health and Psychosocial Support",
             "Les crises laissent des blessures que l'on ne voit pas. Nous offrons un espace sûr pour être écouté, soutenu et restauré.",
             "Promouvoir le bien-être mental, émotionnel et social des personnes affectées par les crises, les violences et les expériences traumatiques.",
             ["Écoute & counseling", "Groupes de parole", "Guérison des traumatismes", "Espaces amis des enfants", "Formation d'aidants communautaires", "Référencement"],
             L("Soutenir ce programme", donate, icon="heart"), "mhpss-care", "Accompagnantes souriantes en blouse rose",
             "3 200", "personnes accompagnées sur le plan psychosocial"),
            ("leadership", "white", False, "03 — LEADERSHIP", "Leadership et discipolat", "Leadership and Discipleship",
             "Des communautés transformées ont besoin de leaders transformés : intègres, proches des gens, tournés vers le service.",
             "Former et accompagner des leaders chrétiens intègres, responsables et visionnaires, capables de servir leurs communautés en appliquant le style de leadership serviteur.",
             ["Écoles de leadership", "Mentorat de pasteurs", "Leadership des femmes & jeunes", "Gestion & gouvernance d'églises", "Artisans de paix"],
             L("Nos formations", news, icon="arrow-right"), "leadership-women", "Groupe de femmes leaders réunies",
             "450+", "leaders et pasteurs formés"),
            ("developpement", "cream", True, "04 — LIVELIHOODS", "Développement socio-économique", "Emergency Assistance and Socio-Economic Development",
             "Après l'urgence vient le temps du relèvement : retrouver un revenu, un métier et la fierté de subvenir aux besoins de sa famille.",
             "Répondre aux besoins immédiats des populations vulnérables et soutenir leur relèvement, leur résilience et leur autonomisation économique.",
             ["Relèvement communautaire", "Renforcement des moyens de subsistance", "Formation professionnelle", "Agriculture & élevage", "Groupes d'épargne (AVEC)", "Petits commerces"],
             L("Voir les projets", projects, icon="arrow-right"), "socio-tailor", "Un jeune homme apprend la couture",
             "1 800", "familles soutenues vers l'autonomie"),
            ("education", "white", False, "05 — EDUCATION", "Éducation", "Education",
             "Le déplacement interrompt l'apprentissage. Nous aidons les enfants et les jeunes à reprendre le chemin de l'école.",
             "Garantir aux enfants et aux jeunes affectés par les crises l'accès à des opportunités d'apprentissage sûres, inclusives et de qualité.",
             ["Frais & fournitures scolaires", "Classes de rattrapage", "Réhabilitation d'écoles", "Formation des enseignants", "Alphabétisation des adultes"],
             L("Scolariser un enfant", donate, icon="heart"), "education-classroom", "Un écolier souriant au tableau noir",
             "5 600", "enfants soutenus dans leur scolarité"),
        ]
        self.save(wwd, body=[
            page_hero("relief-distribution", "What we do", [("Répondre à l'urgence,", False), ("bâtir l'avenir", True)],
                      "Cinq domaines d'intervention complémentaires pour accompagner les communautés de la crise jusqu'à l'autonomie."),
            B("subnav", {"aria_label": "Domaines", "links": [
                {"label": "01 · Aide d'urgence", "anchor": "urgence"},
                {"label": "02 · Santé mentale & SPS", "anchor": "sante-mentale"},
                {"label": "03 · Leadership & discipolat", "anchor": "leadership"},
                {"label": "04 · Développement socio-économique", "anchor": "developpement"},
                {"label": "05 · Éducation", "anchor": "education"}]}),
        ] + [
            B("domain_detail", {"anchor": a, "background": bg, "reverse": rev, "number_label": num, "title": t,
                                "title_en": en, "lead": lead, "objective": obj, "pills": pills, "button": btn,
                                "image": i[img], "image_alt": alt, "float_title": ft, "float_text": fx})
            for a, bg, rev, num, t, en, lead, obj, pills, btn, img, alt, ft, fx in dd
        ] + [
            cta("landscape-kivu", "Get Involved", "Choisissez où votre don agit",
                "Vous pouvez orienter votre soutien vers le domaine qui vous tient à cœur.", cta_default, "normal"),
        ])

        # ---------------- Projets
        self.save(projects, body=[
            page_hero("landscape-kivu", "Our Projects", [("Nos projets", False), ("sur le terrain", False)],
                      "Des réponses concrètes, suivies et évaluées, dans les provinces les plus touchées de la RD Congo."),
            B("stats", {"items": [stat(48000, "Bénéficiaires directs", "+"), stat(4, "Provinces couvertes"),
                                  stat(12, "Projets en cours"), stat(58, "Femmes et filles", " %")],
                        "layout": layout("brown", "tight")}),
            B("projects_grid", {
                "head": head("Portefeuille", "Tous nos projets",
                             "Filtrez par statut pour découvrir les projets en cours, achevés ou planifiés."),
                "projects": [], "show_filters": True, "card_style": "full", "limit": None, "layout": layout(),
            }),
            B("zones_map", {"head": head("Bénéficiaires & zones d'intervention", "Où nous intervenons en RDC",
                                         "Cliquez sur une zone pour la localiser sur la carte."),
                            "layout": layout("cream", anchor="zones")}),
            cta("relief-idps", "Get Involved", "Financez un projet",
                "Entreprises, églises, fondations : devenez partenaire d'un projet et suivez son impact.",
                [L("Devenir partenaire", involve, anchor="partenaire"), L("Nous contacter", contact, style="ghost")],
                "normal"),
        ])

        # ---------------- Actualités
        self.save(news, body=[
            page_hero("relief-idps", "News", [("Nouvelles du terrain", False)],
                      "Activités, événements, formations et histoires de vies transformées."),
            B("stories", {
                "head": head("À la une"),
                "image": i["relief-distribution"], "image_alt": "File de personnes transportant des sacs de vivres",
                "kicker": "Activité de terrain · 28 oct. 2026",
                "title_lines": ["1 200 ménages déplacés", "reçoivent des vivres à Minova"],
                "text": "En partenariat avec cinq églises locales, nos équipes ont distribué riz, haricots, huile et sel à des familles arrivées ces dernières semaines.",
                "link": L("Lire", arts["minova-distribution-vivres"]), "small_stories": [], "layout": layout(),
            }),
            B("news_grid", {"head": head("Toutes les actualités", "Ce qui se passe"), "display": "grid",
                            "category": "", "show_filters": True, "limit": None, "layout": layout("cream")}),
            B("stories", {
                "head": head("Témoignages & histoires d'impact", "Des vies transformées",
                             "Les prénoms ont été modifiés pour protéger les personnes."),
                "image": i["socio-tailor"], "image_alt": "Un jeune homme coud à la machine",
                "kicker": "Formation professionnelle",
                "title_lines": ["Jean-Paul, l'aiguille", "qui a recousu une vie"],
                "text": "« J'avais tout perdu en fuyant Rutshuru. La couture m'a rendu un métier, et l'église une famille. Aujourd'hui je forme six jeunes. »",
                "link": NOLINK(),
                "small_stories": [
                    {"image": i["story-hoop"], "image_alt": "Garçon jouant au cerceau", "kicker": "Éducation",
                     "title": "David, 11 ans, de retour en classe après deux ans", "link": NOLINK()},
                    {"image": i["socio-oranges"], "image_alt": "Commerçantes au marché", "kicker": "Moyens de subsistance",
                     "title": "Maman Esther, commerçante et mentor de 20 femmes", "link": NOLINK()},
                    {"image": i["mhpss-elder"], "image_alt": "Femme âgée sur la route", "kicker": "Santé mentale",
                     "title": "« On m'a écoutée, enfin. Mon cœur respire. »", "link": NOLINK()},
                ],
                "layout": layout(anchor="temoignages"),
            }),
            B("quote", dict(quote_furaha, layout=layout(spacing="no-top"))),
            newsletter("Ne manquez aucune nouvelle", "Nouvelles du terrain et sujets de prière, une fois par mois."),
        ])

        # ---------------- Publications
        self.save(pubs, body=[
            page_hero("education-classroom", "Resources", [("Publications", False), ("& ressources", False)],
                      "Rendre compte, partager nos apprentissages et porter la voix des communautés."),
            B("featured_report", {
                "eyebrow": "Rapport annuel 2025", "title": "Une année aux côtés des déplacés de l'Est",
                "lead": "Résumé de nos réalisations, de nos finances et de nos apprentissages pour l'année 2025.",
                "stats": [{"value": "31 400", "label": "personnes atteintes"}, {"value": "9", "label": "projets menés"},
                          {"value": "87 %", "label": "des fonds aux programmes"}],
                "document": None, "button_label": "Télécharger le résumé (PDF)",
                "image": i["relief-child"], "image_alt": "Une fillette tient une ration alimentaire",
                "layout": layout(),
            }),
            B("publications_grid", {"head": head("Bibliothèque", "Toutes les publications"), "show_filters": True,
                                    "layout": layout("cream")}),
            cta("landscape-bukavu", "Presse & partenaires", "Besoin d'informations ?",
                "Pour toute demande de données, d'entretien ou de document, contactez notre équipe communication.",
                [L("Nous contacter", contact, icon="arrow-right")], "normal"),
        ])

        # ---------------- Contact
        self.save(
            contact,
            body=[page_hero("landscape-bukavu", "Contact Us", [("Parlons ensemble", False)],
                            "Une question, un partenariat, une demande de presse ? Notre équipe vous répond sous 48 heures ouvrées.",
                            compact=True)],
            aside=[B("contact_cards", {
                "eyebrow": "Nos coordonnées", "title": "Restons en contact",
                "cards": [
                    {"icon": "map-pin", "label": "Adresse", "value": "Avenue de la Paix, Goma\nNord-Kivu, RD Congo", "link": ""},
                    {"icon": "phone", "label": "Téléphone", "value": "+243 900 000 000", "link": "tel:+243900000000"},
                    {"icon": "mail", "label": "Adresse électronique", "value": "contact@africaservicesrdc.org",
                     "link": "mailto:contact@africaservicesrdc.org"},
                    {"icon": "clock", "label": "Horaires", "value": "Lun – Ven · 8h00 – 17h00", "link": ""},
                ],
                "socials_title": "Suivez-nous",
            })],
            after_body=[
                B("map_embed", {
                    "head": head("Localisation", "Nous trouver", "Bureau de coordination de l'Est, à Goma."),
                    "embed_url": "https://www.openstreetmap.org/export/embed.html?bbox=29.18%2C-1.70%2C29.27%2C-1.65&layer=mapnik&marker=-1.6792%2C29.2228",
                    "title": "Carte : bureau d'Africa Services Mission à Goma", "layout": layout("cream"),
                }),
                B("faq", {"head": head("Questions fréquentes", "FAQ"), "first_open": False, "layout": layout(), "items": [
                    {"question": "Comment puis-je faire un don ?", "answer": "Rendez-vous sur la page « Faire un don » : vous pouvez donner une fois ou chaque mois, par Mobile Money, carte bancaire ou virement."},
                    {"question": "Puis-je choisir le projet que je soutiens ?", "answer": "Oui. Indiquez le domaine ou le projet dans votre don ou écrivez-nous ; nous affecterons votre contribution en conséquence."},
                    {"question": "Comment devenir partenaire ?", "answer": "Églises, entreprises et fondations peuvent nous écrire en choisissant l'objet « Partenariat ». Nous vous présenterons nos projets et nos modalités de suivi."},
                    {"question": "Recevez-vous des bénévoles internationaux ?", "answer": "Oui, pour des missions ciblées (formation, santé mentale, gestion de projet). Consultez la page « S'impliquer »."},
                ]}),
            ],
        )

        # ---------------- Faire un don
        self.save(donate, body=[
            B("donate_hero", {
                "eyebrow": "Donate", "title_before": "Votre don", "pill_image": i["relief-child"],
                "title_accent": "restaure", "title_after": "une vie",
                "text": "Chaque contribution permet de secourir une famille déplacée, d'accompagner un survivant, de scolariser un enfant ou de lancer une activité qui fait vivre un foyer.",
                "impact_rows": [
                    {"amount": "10 $", "text": "Un kit d'hygiène complet pour une famille déplacée"},
                    {"amount": "25 $", "text": "Des fournitures scolaires pour 5 enfants pendant un an"},
                    {"amount": "100 $", "text": "Un kit de démarrage d'activité pour une mère chef de ménage"},
                    {"amount": "500 $", "text": "Des vivres d'urgence pour 20 familles pendant deux semaines"},
                ],
                "box_title": "Je fais un don", "once_label": "Une fois", "monthly_label": "Chaque mois",
                "amounts": [
                    {"amount": 10, "impact": "Un kit d'hygiène complet pour une famille déplacée."},
                    {"amount": 25, "impact": "Des fournitures scolaires pour 5 enfants pendant une année."},
                    {"amount": 50, "impact": "Un mois de séances d'écoute et de soutien psychosocial pour un survivant."},
                    {"amount": 100, "impact": "Un kit de démarrage d'activité génératrice de revenus pour une mère."},
                    {"amount": 250, "impact": "La formation d'un leader communautaire en leadership serviteur."},
                    {"amount": 500, "impact": "Des vivres d'urgence pour 20 familles pendant deux semaines."},
                ],
                "default_amount": 50,
                "causes": ["Là où le besoin est le plus grand", "Aide d'urgence", "Santé mentale et soutien psychosocial",
                           "Leadership et discipolat", "Développement socio-économique", "Éducation"],
                "button": L("Donner", contact),
                "payment_methods": ["M-Pesa", "Orange Money", "Airtel Money", "Visa / Mastercard", "Virement"],
                "secure_note": "Paiement sécurisé · reçu envoyé par e-mail",
            }),
            B("icon_cards", {
                "head": head("Autres façons de donner", "Virement & Mobile Money",
                             "Indiquez votre nom et « DON » en référence, puis écrivez-nous pour recevoir votre reçu."),
                "style": "ways", "layout": layout(),
                "items": [
                    {"icon": "landmark", "title": "Virement bancaire", "text": "Banque : [à compléter]\nIBAN / Compte : [à compléter]\nSWIFT : [à compléter]", "link": NOLINK(), "anchor": ""},
                    {"icon": "smartphone", "title": "Mobile Money", "text": "M-Pesa, Orange Money, Airtel Money : [numéros à compléter]", "link": NOLINK(), "anchor": ""},
                    {"icon": "church", "title": "Collecte d'église", "text": "Organisez une offrande spéciale ou un dimanche missionnaire pour un projet.", "link": NOLINK(), "anchor": ""},
                    {"icon": "building-2", "title": "Entreprises & fondations", "text": "Mécénat, parrainage de projet ou don en nature : parlons-en.", "link": NOLINK(), "anchor": ""},
                ],
            }),
            B("faq", {"head": head("Transparence", "Votre confiance compte"), "first_open": True, "layout": layout("cream"), "items": [
                {"question": "Comment mon don est-il utilisé ?", "answer": "La grande majorité des fonds va directement aux programmes sur le terrain. Nos rapports annuels détaillent l'utilisation de chaque dollar."},
                {"question": "Vais-je recevoir un reçu ?", "answer": "Oui, un reçu vous est envoyé par e-mail après chaque don."},
                {"question": "Puis-je arrêter mon don mensuel ?", "answer": "À tout moment, sur simple demande par e-mail."},
            ]}),
        ])

        # ---------------- S'impliquer
        F = "formulaire"
        self.save(
            involve,
            body=[
                page_hero("leadership-community", "Get Involved", [("Chacun peut", False), ("restaurer une vie", True)],
                          "Votre temps, vos compétences, vos prières et votre générosité sont des graines d'espérance."),
                B("icon_cards", {
                    "head": head("Comment agir", "Six façons de vous engager",
                                 "Choisissez l'engagement qui vous ressemble ; nous vous accompagnons à chaque étape."),
                    "style": "ways3", "layout": layout(),
                    "items": [
                        {"icon": "heart", "title": "Faire un don", "text": "Ponctuel ou mensuel, votre don finance directement nos programmes.", "link": L("Donner", donate, style="link"), "anchor": ""},
                        {"icon": "hand-helping", "title": "Devenir bénévole", "text": "Sur le terrain ou à distance : santé mentale, éducation, communication, logistique…", "link": L("Postuler", anchor=F, style="link"), "anchor": "benevole"},
                        {"icon": "book-open", "title": "Prier avec nous", "text": "Recevez chaque mois nos sujets de prière et portez les communautés que nous servons.", "link": L("S'inscrire", anchor=F, style="link"), "anchor": ""},
                        {"icon": "church", "title": "Église partenaire", "text": "Associez votre église à un projet, organisez une collecte ou une mission.", "link": L("En parler", anchor=F, style="link"), "anchor": ""},
                        {"icon": "handshake", "title": "Partenaire institutionnel", "text": "Bailleurs, ONG, entreprises : co-construisons des réponses durables.", "link": L("Nous contacter", contact, style="link"), "anchor": "partenaire"},
                        {"icon": "megaphone", "title": "Ambassadeur", "text": "Partagez nos histoires, organisez un événement, mobilisez votre entourage.", "link": L("Rejoindre", anchor=F, style="link"), "anchor": ""},
                    ],
                }),
                B("split", {
                    "image": i["socio-greens"], "image_alt": "Femmes au marché portant des légumes", "reverse": False,
                    "float_title": "", "float_text": "", "eyebrow": "Pourquoi s'engager",
                    "title": "Un engagement qui porte du fruit", "small_title": False, "lead": "", "text": "",
                    "checklist": ["Un impact concret, mesuré et partagé avec vous",
                                  "Une équipe locale enracinée dans les communautés",
                                  "Une formation et un accompagnement pour chaque bénévole",
                                  "Une communauté de foi et d'action dont vous faites partie"],
                    "button": L("Faire un don", donate, icon="heart"), "layout": layout("brown"),
                }),
            ],
            aside=[],
            after_body=[],
        )

        # ---------------- Crédits
        credits = json.loads((IMG_DIR / "credits.json").read_text(encoding="utf-8"))
        self.save(self.credits, body=[B("credits", {
            "title": "Crédits photos",
            "intro": "Les photographies d'illustration proviennent de Wikimedia Commons et sont utilisées selon leurs licences libres (Creative Commons / domaine public). Elles seront remplacées par les photos de terrain d'ASM.",
            "items": [{"filename": name, "author": c["artist"], "url": c["url"], "license": c["license"]}
                      for name, c in credits.items()],
        })])

        # Les articles sont publiés tels quels.
        for a in self.articles.values():
            a.save_revision().publish()

    # -------------------------------------------------------------- paramètres
    def fill_settings(self):
        site = Site.objects.get(root_page=self.home)
        s = SiteSettings.for_site(site)
        s.name = "Africa Services Mission"
        s.short_name = "ASM"
        s.logo_subtitle = ""
        s.slogan_fr = "Restaurer les vies et transformer les communautés"
        s.slogan_en = "Restoring Lives and Transforming Communities"
        s.phone = "+243 900 000 000"
        s.email = "contact@africaservicesrdc.org"
        s.address = "Avenue de la Paix, Goma, Nord-Kivu, RD Congo"
        s.footer_about = ("Organisation internationale à base de foi chrétienne intervenant en RD Congo dans le relief, "
                          "la santé mentale et le soutien psychosocial, le développement socio-économique et l'éducation.")
        s.facebook = s.instagram = s.linkedin = s.youtube = ""
        s.donate_page, s.involve_page = self.donate, self.involve
        s.contact_page, s.credits_page = self.contact, self.credits

        def fl(label, page, anchor=""):
            return {"label": label, "page": page.pk, "url": "", "anchor": anchor}

        s.footer_columns = [
            B("column", {"title": "Organisation", "links": [
                fl("À propos", self.about), fl("Nos valeurs", self.about, "valeurs"), fl("Nos projets", self.projects),
                fl("Actualités", self.news), fl("Publications", self.pubs)]}),
            B("column", {"title": "Domaines", "links": [
                fl("Aide d'urgence", self.whatwedo, "urgence"), fl("Santé mentale & SPS", self.whatwedo, "sante-mentale"),
                fl("Leadership & discipolat", self.whatwedo, "leadership"),
                fl("Développement socio-économique", self.whatwedo, "developpement"),
                fl("Éducation", self.whatwedo, "education")]}),
        ]
        s.save()
