"""Blocs StreamField : chaque bloc reproduit une section du site d'origine
avec ses classes CSS, pour que l'équipe compose librement chaque page."""
from wagtail import blocks
from wagtail.documents.blocks import DocumentChooserBlock
from wagtail.images.blocks import ImageChooserBlock
from wagtail.snippets.blocks import SnippetChooserBlock

ICON_HELP = "Nom d'une icône Lucide (voir lucide.dev/icons), par ex. heart, map-pin, users."


# ---------------------------------------------------------------- communs
class LinkValue(blocks.StructValue):
    def href(self):
        page = self.get("page")
        url = (self.get("url") or "").strip()
        anchor = (self.get("anchor") or "").strip().lstrip("#")
        base = page.specific.url if page else url
        if anchor:
            base = f"{base or ''}#{anchor}"
        return base or "#"

    def is_set(self):
        return bool(self.get("label"))


class LinkBlock(blocks.StructBlock):
    label = blocks.CharBlock(label="Libellé", required=False)
    page = blocks.PageChooserBlock(label="Page du site", required=False)
    url = blocks.CharBlock(
        label="ou adresse (URL)", required=False,
        help_text="Utilisé si aucune page n'est choisie (https://…, mailto:…, tel:…).",
    )
    anchor = blocks.CharBlock(label="Ancre", required=False, help_text="Ex. formulaire (sans #).")
    style = blocks.ChoiceBlock(
        label="Style",
        choices=[
            ("primary", "Bouton orange"),
            ("outline", "Bouton contour"),
            ("ghost", "Bouton transparent"),
            ("light", "Bouton blanc"),
            ("link", "Lien fléché"),
        ],
        default="primary",
    )
    icon = blocks.CharBlock(label="Icône", required=False, help_text=ICON_HELP)

    class Meta:
        value_class = LinkValue
        icon = "link"
        label = "Lien / bouton"


class LayoutBlock(blocks.StructBlock):
    anchor = blocks.CharBlock(
        label="Ancre (id)", required=False,
        help_text="Identifiant pour les liens internes, ex. valeurs → /a-propos/#valeurs",
    )
    background = blocks.ChoiceBlock(
        label="Fond",
        choices=[("white", "Blanc"), ("cream", "Crème"), ("brown", "Brun")],
        default="white",
    )
    spacing = blocks.ChoiceBlock(
        label="Marges",
        choices=[("normal", "Normales"), ("tight", "Réduites"), ("no-top", "Sans marge en haut")],
        default="normal",
    )

    class Meta:
        icon = "cog"
        label = "Mise en page"


class SectionHeadBlock(blocks.StructBlock):
    eyebrow = blocks.CharBlock(label="Sur-titre", required=False)
    title = blocks.CharBlock(label="Titre", required=False)
    text = blocks.TextBlock(label="Texte", required=False)
    button = LinkBlock(label="Bouton (optionnel)", required=False)

    class Meta:
        icon = "title"
        label = "En-tête de section"


class StatItemBlock(blocks.StructBlock):
    number = blocks.IntegerBlock(label="Nombre")
    prefix = blocks.CharBlock(label="Préfixe", required=False)
    suffix = blocks.CharBlock(label="Suffixe", required=False, help_text="Ex. + ou  %")
    label = blocks.CharBlock(label="Libellé")

    class Meta:
        icon = "order"


def image_fields():
    return (
        ImageChooserBlock(label="Image"),
        blocks.CharBlock(label="Texte alternatif", required=False),
    )


# ---------------------------------------------------------------- en-têtes de page
class HomeHeroBlock(blocks.StructBlock):
    eyebrow = blocks.CharBlock(label="Sur-titre", required=False)
    title_before = blocks.CharBlock(label="Titre : début")
    title_accent = blocks.CharBlock(label="Titre : mot mis en valeur", required=False)
    title_after = blocks.CharBlock(label="Titre : fin", required=False)
    text = blocks.TextBlock(label="Texte", required=False)
    buttons = blocks.ListBlock(LinkBlock(), label="Boutons", default=[])
    image, image_alt = image_fields()
    badge_icon = blocks.CharBlock(label="Badge : icône", required=False, help_text=ICON_HELP)
    badge_title = blocks.CharBlock(label="Badge : titre", required=False)
    badge_subtitle = blocks.CharBlock(label="Badge : sous-titre", required=False)
    quote = blocks.TextBlock(label="Texte sous la photo", required=False)
    stats = blocks.ListBlock(StatItemBlock(), label="Chiffres", default=[])

    class Meta:
        icon = "pick"
        label = "Accueil : grand bandeau"
        template = "blocks/home_hero.html"


class TitleLineBlock(blocks.StructBlock):
    text = blocks.CharBlock(label="Texte")
    orange = blocks.BooleanBlock(label="Surligné en orange", required=False)


class PageHeroBlock(blocks.StructBlock):
    image, image_alt = image_fields()
    eyebrow = blocks.CharBlock(label="Sur-titre", required=False)
    title_lines = blocks.ListBlock(TitleLineBlock(), label="Lignes du titre", min_num=1)
    intro = blocks.TextBlock(label="Introduction", required=False)
    compact = blocks.BooleanBlock(label="Bandeau moins haut", required=False)

    class Meta:
        icon = "image"
        label = "Bandeau photo de page"
        template = "blocks/page_hero.html"


class ImpactRowBlock(blocks.StructBlock):
    amount = blocks.CharBlock(label="Montant affiché", help_text="Ex. 10 $")
    text = blocks.CharBlock(label="Ce que permet ce montant")


class DonateAmountBlock(blocks.StructBlock):
    amount = blocks.IntegerBlock(label="Montant (USD)")
    impact = blocks.CharBlock(label="Impact affiché quand ce montant est choisi")


class DonateHeroBlock(blocks.StructBlock):
    eyebrow = blocks.CharBlock(label="Sur-titre", required=False)
    title_before = blocks.CharBlock(label="Titre : début")
    pill_image = ImageChooserBlock(label="Petite photo dans le titre", required=False)
    title_accent = blocks.CharBlock(label="Titre : mot mis en valeur", required=False)
    title_after = blocks.CharBlock(label="Titre : fin", required=False)
    text = blocks.TextBlock(label="Texte", required=False)
    impact_rows = blocks.ListBlock(ImpactRowBlock(), label="Tableau d'impact", default=[])
    box_title = blocks.CharBlock(label="Titre de la boîte de don", default="Je fais un don")
    once_label = blocks.CharBlock(label="Libellé « une fois »", default="Une fois")
    monthly_label = blocks.CharBlock(label="Libellé « chaque mois »", default="Chaque mois")
    amounts = blocks.ListBlock(DonateAmountBlock(), label="Montants proposés", min_num=1)
    default_amount = blocks.IntegerBlock(label="Montant sélectionné par défaut", default=50)
    causes = blocks.ListBlock(blocks.CharBlock(), label="Affectations possibles", default=[])
    button = LinkBlock(label="Lien du bouton de paiement", help_text="Le libellé est généré automatiquement (« Donner 50 $ »).")
    payment_methods = blocks.ListBlock(blocks.CharBlock(), label="Moyens de paiement", default=[])
    secure_note = blocks.CharBlock(label="Mention de sécurité", required=False)

    class Meta:
        icon = "pick"
        label = "Don : bandeau et formulaire"
        template = "blocks/donate_hero.html"

    def get_context(self, value, parent_context=None):
        ctx = super().get_context(value, parent_context)
        ctx["impacts"] = {str(a["amount"]): a["impact"] for a in value["amounts"]}
        return ctx


# ---------------------------------------------------------------- sections de contenu
class SubnavLinkBlock(blocks.StructBlock):
    label = blocks.CharBlock(label="Libellé")
    anchor = blocks.CharBlock(label="Ancre visée", help_text="Identifiant d'une section de la page, sans #.")


class SubnavBlock(blocks.StructBlock):
    aria_label = blocks.CharBlock(label="Nom (accessibilité)", default="Sections de la page")
    links = blocks.ListBlock(SubnavLinkBlock(), label="Liens")

    class Meta:
        icon = "list-ul"
        label = "Sous-navigation collante"
        template = "blocks/subnav.html"


class StatsBlock(blocks.StructBlock):
    items = blocks.ListBlock(StatItemBlock(), label="Chiffres", min_num=1)
    layout = LayoutBlock()

    class Meta:
        icon = "order"
        label = "Chiffres clés"
        template = "blocks/stats.html"


class DomainItemBlock(blocks.StructBlock):
    number = blocks.CharBlock(label="Numéro", required=False, help_text="Ex. 01")
    icon = blocks.CharBlock(label="Icône", help_text=ICON_HELP)
    small = blocks.CharBlock(label="Petit libellé", required=False)
    title = blocks.CharBlock(label="Titre")
    text = blocks.TextBlock(label="Texte")
    link = LinkBlock(label="Lien")


class DomainsGridBlock(blocks.StructBlock):
    head = SectionHeadBlock(label="En-tête")
    items = blocks.ListBlock(DomainItemBlock(), label="Domaines")
    layout = LayoutBlock()

    class Meta:
        icon = "grip"
        label = "Grille des domaines"
        template = "blocks/domains_grid.html"


class SplitBlock(blocks.StructBlock):
    image, image_alt = image_fields()
    reverse = blocks.BooleanBlock(label="Image à droite", required=False)
    float_title = blocks.CharBlock(label="Carte orange : chiffre / titre", required=False)
    float_text = blocks.CharBlock(label="Carte orange : texte", required=False)
    eyebrow = blocks.CharBlock(label="Sur-titre", required=False)
    title = blocks.CharBlock(label="Titre", required=False)
    small_title = blocks.BooleanBlock(label="Titre plus petit", required=False)
    lead = blocks.TextBlock(label="Chapô", required=False)
    text = blocks.RichTextBlock(label="Texte", required=False, features=["bold", "italic", "link", "ol", "ul"])
    checklist = blocks.ListBlock(
        blocks.CharBlock(), label="Liste à coches", default=[],
        help_text="Entourez un mot de ** pour le mettre en gras, ex. **Secourir** les personnes…",
    )
    button = LinkBlock(label="Bouton", required=False)
    layout = LayoutBlock()

    class Meta:
        icon = "doc-full"
        label = "Image + texte"
        template = "blocks/split.html"


class IconCardBlock(blocks.StructBlock):
    icon = blocks.CharBlock(label="Icône", required=False, help_text=ICON_HELP)
    title = blocks.CharBlock(label="Titre")
    text = blocks.TextBlock(label="Texte", required=False)
    link = LinkBlock(label="Lien", required=False)
    anchor = blocks.CharBlock(label="Ancre (id)", required=False)


class IconCardsBlock(blocks.StructBlock):
    head = SectionHeadBlock(label="En-tête", required=False)
    style = blocks.ChoiceBlock(
        label="Présentation",
        choices=[
            ("vm", "Bandeau brun en 3 colonnes (vision / mission)"),
            ("values", "Cartes valeurs (3 colonnes)"),
            ("steps", "Étapes numérotées (4 colonnes)"),
            ("ways", "Cartes avec icône (4 colonnes)"),
            ("ways3", "Cartes avec icône (3 colonnes)"),
        ],
        default="values",
    )
    items = blocks.ListBlock(IconCardBlock(), label="Cartes")
    layout = LayoutBlock()

    class Meta:
        icon = "grip"
        label = "Cartes à icônes / étapes"
        template = "blocks/icon_cards.html"


class DomainDetailBlock(blocks.StructBlock):
    anchor = blocks.CharBlock(label="Ancre (id)", required=False)
    background = blocks.ChoiceBlock(label="Fond", choices=[("white", "Blanc"), ("cream", "Crème")], default="white")
    reverse = blocks.BooleanBlock(label="Image à gauche", required=False)
    number_label = blocks.CharBlock(label="Numéro / libellé", required=False, help_text="Ex. 01 — RELIEF")
    title = blocks.CharBlock(label="Titre")
    title_en = blocks.CharBlock(label="Titre anglais", required=False)
    lead = blocks.TextBlock(label="Chapô", required=False)
    objective = blocks.TextBlock(label="Objectif", required=False)
    pills = blocks.ListBlock(blocks.CharBlock(), label="Activités", default=[])
    button = LinkBlock(label="Bouton", required=False)
    image, image_alt = image_fields()
    float_title = blocks.CharBlock(label="Carte orange : chiffre", required=False)
    float_text = blocks.CharBlock(label="Carte orange : texte", required=False)

    class Meta:
        icon = "doc-full-inverse"
        label = "Domaine d'intervention détaillé"
        template = "blocks/domain_detail.html"


class SmallStoryBlock(blocks.StructBlock):
    image, image_alt = image_fields()
    kicker = blocks.CharBlock(label="Étiquette", required=False)
    title = blocks.CharBlock(label="Titre")
    link = LinkBlock(label="Lien", required=False)


class StoriesBlock(blocks.StructBlock):
    head = SectionHeadBlock(label="En-tête", required=False)
    image, image_alt = image_fields()
    kicker = blocks.CharBlock(label="Étiquette", required=False)
    title_lines = blocks.ListBlock(blocks.CharBlock(), label="Lignes du titre", min_num=1)
    text = blocks.TextBlock(label="Texte", required=False)
    link = LinkBlock(label="Lien de l'histoire principale", required=False)
    small_stories = blocks.ListBlock(SmallStoryBlock(), label="Petites histoires", default=[])
    layout = LayoutBlock()

    class Meta:
        icon = "openquote"
        label = "Histoires (grande photo)"
        template = "blocks/stories.html"


class QuoteBlock(blocks.StructBlock):
    image, image_alt = image_fields()
    quote = blocks.TextBlock(label="Citation")
    author = blocks.CharBlock(label="Auteur")
    role = blocks.CharBlock(label="Précision", required=False)
    layout = LayoutBlock()

    class Meta:
        icon = "openquote"
        label = "Témoignage"
        template = "blocks/quote.html"


class CtaBlock(blocks.StructBlock):
    image = ImageChooserBlock(label="Image de fond")
    eyebrow = blocks.CharBlock(label="Sur-titre", required=False)
    title = blocks.CharBlock(label="Titre")
    text = blocks.TextBlock(label="Texte", required=False)
    buttons = blocks.ListBlock(LinkBlock(), label="Boutons", default=[])
    layout = LayoutBlock()

    class Meta:
        icon = "pick"
        label = "Appel à l'action"
        template = "blocks/cta.html"


class NewsletterBlock(blocks.StructBlock):
    title = blocks.CharBlock(label="Titre", default="Rejoignez la communauté d'impact")
    text = blocks.TextBlock(label="Texte", required=False)
    button_label = blocks.CharBlock(label="Bouton", default="S'abonner")
    success_message = blocks.CharBlock(label="Message de confirmation", default="Merci ! Votre inscription est bien prise en compte.")
    layout = LayoutBlock()

    class Meta:
        icon = "mail"
        label = "Inscription à la lettre d'information"
        template = "blocks/newsletter.html"


class FaqItemBlock(blocks.StructBlock):
    question = blocks.CharBlock(label="Question")
    answer = blocks.TextBlock(label="Réponse")


class FaqBlock(blocks.StructBlock):
    head = SectionHeadBlock(label="En-tête", required=False)
    items = blocks.ListBlock(FaqItemBlock(), label="Questions")
    first_open = blocks.BooleanBlock(label="Première question ouverte", required=False)
    layout = LayoutBlock()

    class Meta:
        icon = "help"
        label = "Questions fréquentes"
        template = "blocks/faq.html"


class ContactCardBlock(blocks.StructBlock):
    icon = blocks.CharBlock(label="Icône", help_text=ICON_HELP)
    label = blocks.CharBlock(label="Libellé")
    value = blocks.TextBlock(label="Valeur")
    link = blocks.CharBlock(label="Lien", required=False, help_text="Ex. tel:+243… ou mailto:…")


class ContactCardsBlock(blocks.StructBlock):
    eyebrow = blocks.CharBlock(label="Sur-titre", required=False)
    title = blocks.CharBlock(label="Titre", required=False)
    cards = blocks.ListBlock(ContactCardBlock(), label="Cartes")
    socials_title = blocks.CharBlock(
        label="Titre des réseaux sociaux", required=False,
        help_text="Laisser vide pour masquer les réseaux (définis dans Paramètres > Site).",
    )

    class Meta:
        icon = "user"
        label = "Coordonnées"
        template = "blocks/contact_cards.html"


class MapEmbedBlock(blocks.StructBlock):
    head = SectionHeadBlock(label="En-tête", required=False)
    embed_url = blocks.URLBlock(label="Adresse de la carte intégrée (OpenStreetMap / Google Maps)")
    title = blocks.CharBlock(label="Titre (accessibilité)", default="Carte")
    layout = LayoutBlock()

    class Meta:
        icon = "site"
        label = "Carte intégrée"
        template = "blocks/map_embed.html"


class ReportStatBlock(blocks.StructBlock):
    value = blocks.CharBlock(label="Valeur")
    label = blocks.CharBlock(label="Libellé")


class FeaturedReportBlock(blocks.StructBlock):
    eyebrow = blocks.CharBlock(label="Sur-titre", required=False)
    title = blocks.CharBlock(label="Titre")
    lead = blocks.TextBlock(label="Chapô", required=False)
    stats = blocks.ListBlock(ReportStatBlock(), label="Chiffres", default=[])
    document = DocumentChooserBlock(label="Document à télécharger", required=False)
    button_label = blocks.CharBlock(label="Libellé du bouton", default="Télécharger le résumé (PDF)")
    image, image_alt = image_fields()
    layout = LayoutBlock()

    class Meta:
        icon = "doc-full"
        label = "Rapport mis en avant"
        template = "blocks/featured_report.html"


class CreditItemBlock(blocks.StructBlock):
    filename = blocks.CharBlock(label="Photo")
    author = blocks.CharBlock(label="Auteur")
    url = blocks.URLBlock(label="Source")
    license = blocks.CharBlock(label="Licence")


class CreditsBlock(blocks.StructBlock):
    title = blocks.CharBlock(label="Titre")
    intro = blocks.TextBlock(label="Introduction", required=False)
    items = blocks.ListBlock(CreditItemBlock(), label="Crédits")

    class Meta:
        icon = "list-ul"
        label = "Crédits photos"
        template = "blocks/credits.html"


class RichTextSectionBlock(blocks.StructBlock):
    title = blocks.CharBlock(label="Titre", required=False)
    body = blocks.RichTextBlock(label="Texte")
    narrow = blocks.BooleanBlock(label="Colonne étroite", required=False, default=True)
    layout = LayoutBlock()

    class Meta:
        icon = "pilcrow"
        label = "Texte libre"
        template = "blocks/rich_text.html"


# ---------------------------------------------------------------- blocs dynamiques
class ProjectsGridBlock(blocks.StructBlock):
    head = SectionHeadBlock(label="En-tête", required=False)
    projects = blocks.ListBlock(
        SnippetChooserBlock("core.Project"), label="Projets choisis", default=[],
        help_text="Laisser vide pour afficher tous les projets (Contenus du site > Projets).",
    )
    show_filters = blocks.BooleanBlock(label="Afficher les filtres par statut", required=False)
    card_style = blocks.ChoiceBlock(
        label="Style des cartes",
        choices=[("full", "Complet (période, bénéficiaires, statut)"), ("compact", "Compact (accueil)")],
        default="full",
    )
    limit = blocks.IntegerBlock(label="Nombre maximum", required=False)
    layout = LayoutBlock()

    class Meta:
        icon = "folder-open-inverse"
        label = "Projets"
        template = "blocks/projects_grid.html"

    def get_context(self, value, parent_context=None):
        from .models import Project

        ctx = super().get_context(value, parent_context)
        chosen = [p for p in value["projects"] if p]
        items = chosen or list(Project.objects.all())
        if value.get("limit"):
            items = items[: value["limit"]]
        ctx["items"] = items
        ctx["filters"] = Project.STATUS_CHOICES
        return ctx


class ZonesMapBlock(blocks.StructBlock):
    head = SectionHeadBlock(label="En-tête", required=False)
    layout = LayoutBlock()

    class Meta:
        icon = "site"
        label = "Carte des zones d'intervention"
        template = "blocks/zones_map.html"

    def get_context(self, value, parent_context=None):
        from .models import Zone

        ctx = super().get_context(value, parent_context)
        ctx["zones"] = [
            {"name": z.name, "city": z.cities, "lat": float(z.latitude), "lng": float(z.longitude),
             "people": z.beneficiaries, "focus": z.focus}
            for z in Zone.objects.all()
        ]
        return ctx


class NewsGridBlock(blocks.StructBlock):
    head = SectionHeadBlock(label="En-tête", required=False)
    display = blocks.ChoiceBlock(
        label="Présentation",
        choices=[("mosaic", "Mosaïque (4 dernières, accueil)"), ("grid", "Grille de cartes")],
        default="grid",
    )
    category = blocks.ChoiceBlock(
        label="Catégorie", required=False,
        choices=[("terrain", "Activités de terrain"), ("events", "Événements & formations"), ("stories", "Témoignages")],
    )
    show_filters = blocks.BooleanBlock(label="Afficher les filtres", required=False)
    limit = blocks.IntegerBlock(label="Nombre maximum", required=False)
    layout = LayoutBlock()

    class Meta:
        icon = "list-ul"
        label = "Actualités"
        template = "blocks/news_grid.html"

    def get_context(self, value, parent_context=None):
        from .models import ArticlePage

        ctx = super().get_context(value, parent_context)
        qs = ArticlePage.objects.live().public().order_by("-date", "-first_published_at")
        if value.get("category"):
            qs = qs.filter(category=value["category"])
        limit = value.get("limit") or (4 if value["display"] == "mosaic" else None)
        ctx["items"] = list(qs[:limit] if limit else qs)
        ctx["filters"] = ArticlePage.CATEGORY_CHOICES
        return ctx


class PublicationsGridBlock(blocks.StructBlock):
    head = SectionHeadBlock(label="En-tête", required=False)
    show_filters = blocks.BooleanBlock(label="Afficher les filtres", required=False, default=True)
    layout = LayoutBlock()

    class Meta:
        icon = "doc-full"
        label = "Publications"
        template = "blocks/publications_grid.html"

    def get_context(self, value, parent_context=None):
        from .models import Publication

        ctx = super().get_context(value, parent_context)
        ctx["items"] = Publication.objects.all()
        ctx["filters"] = Publication.CATEGORY_CHOICES
        return ctx


# ---------------------------------------------------------------- assemblages
CONTENT_BLOCKS = [
    ("subnav", SubnavBlock()),
    ("stats", StatsBlock()),
    ("domains_grid", DomainsGridBlock()),
    ("split", SplitBlock()),
    ("icon_cards", IconCardsBlock()),
    ("domain_detail", DomainDetailBlock()),
    ("stories", StoriesBlock()),
    ("quote", QuoteBlock()),
    ("cta", CtaBlock()),
    ("newsletter", NewsletterBlock()),
    ("faq", FaqBlock()),
    ("map_embed", MapEmbedBlock()),
    ("featured_report", FeaturedReportBlock()),
    ("projects_grid", ProjectsGridBlock()),
    ("zones_map", ZonesMapBlock()),
    ("news_grid", NewsGridBlock()),
    ("publications_grid", PublicationsGridBlock()),
    ("credits", CreditsBlock()),
    ("rich_text", RichTextSectionBlock()),
]

PAGE_BLOCKS = [
    ("home_hero", HomeHeroBlock()),
    ("page_hero", PageHeroBlock()),
    ("donate_hero", DonateHeroBlock()),
] + CONTENT_BLOCKS

ASIDE_BLOCKS = [
    ("contact_cards", ContactCardsBlock()),
    ("rich_text", blocks.RichTextBlock(label="Texte", icon="pilcrow")),
]


class FooterLinkBlock(blocks.StructBlock):
    label = blocks.CharBlock(label="Libellé")
    page = blocks.PageChooserBlock(label="Page", required=False)
    url = blocks.CharBlock(label="ou adresse", required=False)
    anchor = blocks.CharBlock(label="Ancre", required=False)

    class Meta:
        value_class = LinkValue


class FooterColumnBlock(blocks.StructBlock):
    title = blocks.CharBlock(label="Titre de colonne")
    links = blocks.ListBlock(FooterLinkBlock(), label="Liens")

    class Meta:
        icon = "list-ul"
        label = "Colonne"
