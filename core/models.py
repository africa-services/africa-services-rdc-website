from django.db import models
from django.utils.functional import cached_property
from modelcluster.fields import ParentalKey
from wagtail.admin.panels import FieldPanel, FieldRowPanel, InlinePanel, MultiFieldPanel
from wagtail.contrib.forms.models import AbstractEmailForm, AbstractFormField
from wagtail.contrib.forms.panels import FormSubmissionsPanel
from wagtail.contrib.settings.models import BaseSiteSetting, register_setting
from wagtail.fields import RichTextField, StreamField
from wagtail.models import Page
from wagtail.search import index

from .blocks import ASIDE_BLOCKS, CONTENT_BLOCKS, PAGE_BLOCKS, FooterColumnBlock


# =================================================================== paramètres
@register_setting(icon="cog")
class SiteSettings(BaseSiteSetting):
    name = models.CharField("Nom", max_length=120, default="Africa Services Mission")
    short_name = models.CharField("Sigle", max_length=30, default="ASM")
    logo_subtitle = models.CharField("Sous-titre du logo (pied de page)", max_length=60, blank=True, default="")
    slogan_fr = models.CharField("Slogan (français)", max_length=200, blank=True)
    slogan_en = models.CharField("Slogan (anglais)", max_length=200, blank=True)
    phone = models.CharField("Téléphone", max_length=40, blank=True)
    email = models.EmailField("E-mail", blank=True)
    address = models.CharField("Adresse", max_length=255, blank=True)
    footer_about = models.TextField("Présentation (pied de page)", blank=True)
    facebook = models.URLField("Facebook", blank=True)
    instagram = models.URLField("Instagram", blank=True)
    linkedin = models.URLField("LinkedIn", blank=True)
    youtube = models.URLField("YouTube", blank=True)

    involve_page = models.ForeignKey(
        "wagtailcore.Page", verbose_name="Page « S'impliquer »", null=True, blank=True,
        on_delete=models.SET_NULL, related_name="+",
    )
    involve_label = models.CharField("Libellé « S'impliquer » (barre du haut)", max_length=60, default="S'impliquer")
    involve_button_label = models.CharField("Libellé du bouton contour de l'en-tête", max_length=60, default="Get Involved")
    donate_page = models.ForeignKey(
        "wagtailcore.Page", verbose_name="Page « Faire un don »", null=True, blank=True,
        on_delete=models.SET_NULL, related_name="+",
    )
    donate_label = models.CharField("Libellé du bouton de don", max_length=60, default="Faire un don")
    credits_page = models.ForeignKey(
        "wagtailcore.Page", verbose_name="Page « Crédits photos »", null=True, blank=True,
        on_delete=models.SET_NULL, related_name="+",
    )
    contact_page = models.ForeignKey(
        "wagtailcore.Page", verbose_name="Page « Contact »", null=True, blank=True,
        on_delete=models.SET_NULL, related_name="+",
    )
    footer_columns = StreamField(
        [("column", FooterColumnBlock())], verbose_name="Colonnes de liens du pied de page", blank=True,
    )

    panels = [
        MultiFieldPanel(
            [FieldRowPanel([FieldPanel("name"), FieldPanel("short_name")]),
             FieldPanel("logo_subtitle"), FieldPanel("slogan_fr"), FieldPanel("slogan_en")],
            heading="Identité",
        ),
        MultiFieldPanel(
            [FieldRowPanel([FieldPanel("phone"), FieldPanel("email")]), FieldPanel("address")],
            heading="Coordonnées",
        ),
        MultiFieldPanel(
            [FieldPanel("facebook"), FieldPanel("instagram"), FieldPanel("linkedin"), FieldPanel("youtube")],
            heading="Réseaux sociaux",
        ),
        MultiFieldPanel(
            [FieldRowPanel([FieldPanel("donate_page"), FieldPanel("donate_label")]),
             FieldRowPanel([FieldPanel("involve_page"), FieldPanel("involve_label")]),
             FieldPanel("involve_button_label"),
             FieldRowPanel([FieldPanel("contact_page"), FieldPanel("credits_page")])],
            heading="Boutons et liens de l'en-tête",
        ),
        MultiFieldPanel([FieldPanel("footer_about"), FieldPanel("footer_columns")], heading="Pied de page"),
    ]

    class Meta:
        verbose_name = "Site ASM"

    @property
    def phone_link(self):
        return "".join(self.phone.split())


# =================================================================== pages
class BasePage(Page):
    """Méthodes partagées par les pages du site."""

    class Meta:
        abstract = True

    @cached_property
    def breadcrumbs(self):
        return [p for p in self.get_ancestors().specific() if p.depth > 1]


class HomePage(BasePage):
    body = StreamField(PAGE_BLOCKS, verbose_name="Sections", blank=True)

    content_panels = Page.content_panels + [FieldPanel("body")]
    search_fields = Page.search_fields + [index.SearchField("body")]

    max_count = 1
    parent_page_types = ["wagtailcore.Page"]
    template = "core/content_page.html"

    class Meta:
        verbose_name = "Page d'accueil"


class ContentPage(BasePage):
    body = StreamField(PAGE_BLOCKS, verbose_name="Sections", blank=True)

    content_panels = Page.content_panels + [FieldPanel("body")]
    search_fields = Page.search_fields + [index.SearchField("body")]
    template = "core/content_page.html"

    class Meta:
        verbose_name = "Page de contenu"


class ArticleIndexPage(BasePage):
    body = StreamField(PAGE_BLOCKS, verbose_name="Sections", blank=True,
                       help_text="Ajoutez un bloc « Actualités » pour lister les articles publiés sous cette page.")

    content_panels = Page.content_panels + [FieldPanel("body")]
    subpage_types = ["core.ArticlePage"]
    template = "core/content_page.html"

    class Meta:
        verbose_name = "Page des actualités"


class ArticlePage(BasePage):
    CATEGORY_CHOICES = [
        ("terrain", "Activités de terrain"),
        ("events", "Événements & formations"),
        ("stories", "Témoignages"),
    ]
    date = models.DateField("Date")
    category = models.CharField("Catégorie (filtre)", max_length=20, choices=CATEGORY_CHOICES, default="terrain")
    label = models.CharField("Étiquette", max_length=60, help_text="Ex. Activité de terrain, Formation, Communiqué")
    label_orange = models.BooleanField("Étiquette orange", default=False)
    place = models.CharField("Lieu", max_length=80, blank=True)
    image = models.ForeignKey("wagtailimages.Image", verbose_name="Image", null=True, blank=True,
                              on_delete=models.SET_NULL, related_name="+")
    summary = models.TextField("Résumé", blank=True)
    body = RichTextField("Texte", blank=True)
    extra = StreamField(CONTENT_BLOCKS, verbose_name="Sections supplémentaires", blank=True)

    content_panels = Page.content_panels + [
        FieldRowPanel([FieldPanel("date"), FieldPanel("place")]),
        FieldRowPanel([FieldPanel("category"), FieldPanel("label"), FieldPanel("label_orange")]),
        FieldPanel("image"),
        FieldPanel("summary"),
        FieldPanel("body"),
        FieldPanel("extra"),
    ]
    search_fields = Page.search_fields + [index.SearchField("summary"), index.SearchField("body")]
    parent_page_types = ["core.ArticleIndexPage"]
    subpage_types = []

    class Meta:
        verbose_name = "Actualité"
        verbose_name_plural = "Actualités"


class FormField(AbstractFormField):
    page = ParentalKey("FormPage", on_delete=models.CASCADE, related_name="form_fields")


class FormPage(BasePage, AbstractEmailForm):
    body = StreamField(PAGE_BLOCKS, verbose_name="Sections avant le formulaire", blank=True)
    layout = models.CharField(
        "Mise en page du formulaire", max_length=10, default="side",
        choices=[("side", "Coordonnées à gauche, formulaire à droite"), ("center", "Formulaire centré")],
    )
    aside = StreamField(ASIDE_BLOCKS, verbose_name="Colonne de gauche", blank=True)
    form_anchor = models.CharField("Ancre de la section formulaire", max_length=50, blank=True, default="formulaire")
    form_eyebrow = models.CharField("Sur-titre du formulaire", max_length=120, blank=True)
    form_title = models.CharField("Titre du formulaire", max_length=200, default="Envoyez-nous un message")
    form_intro = models.CharField("Texte sous le titre", max_length=255, blank=True,
                                  default="Les champs marqués * sont obligatoires.")
    consent_text = models.CharField("Case de consentement", max_length=255, blank=True,
                                    help_text="Laisser vide pour ne pas afficher de case à cocher.")
    submit_label = models.CharField("Bouton d'envoi", max_length=60, default="Envoyer")
    thank_you_text = models.CharField("Message de remerciement", max_length=255,
                                      default="Merci ! Votre message a bien été envoyé.")
    after_body = StreamField(PAGE_BLOCKS, verbose_name="Sections après le formulaire", blank=True)

    content_panels = AbstractEmailForm.content_panels + [
        FormSubmissionsPanel(),
        FieldPanel("body"),
        MultiFieldPanel(
            [FieldPanel("layout"), FieldPanel("aside"), FieldPanel("form_anchor"), FieldPanel("form_eyebrow"),
             FieldPanel("form_title"), FieldPanel("form_intro")],
            heading="Bloc formulaire",
        ),
        InlinePanel("form_fields", label="Champs du formulaire"),
        MultiFieldPanel(
            [FieldPanel("consent_text"), FieldPanel("submit_label"), FieldPanel("thank_you_text")],
            heading="Envoi",
        ),
        FieldPanel("after_body"),
        MultiFieldPanel(
            [FieldRowPanel([FieldPanel("from_address"), FieldPanel("to_address")]), FieldPanel("subject")],
            heading="Notification par e-mail (optionnelle)",
        ),
    ]
    template = "core/form_page.html"
    landing_page_template = "core/form_page.html"

    class Meta:
        verbose_name = "Page avec formulaire"

    def get_form(self, *args, **kwargs):
        form = super().get_form(*args, **kwargs)
        from django import forms as djforms

        for name, field in form.fields.items():
            field.widget.attrs.setdefault("id", f"f-{name}")
            if isinstance(field, djforms.ChoiceField) and isinstance(field.widget, djforms.Select) \
                    and not isinstance(field.widget, djforms.SelectMultiple):
                choices = [c for c in field.choices if c[0] != ""]
                field.choices = [("", "Choisir…")] + choices
                if field.required:
                    field.widget.attrs["required"] = True
        return form

    def render_landing_page(self, request, form_submission=None, *args, **kwargs):
        context = self.get_context(request)
        context["form"] = self.get_form(page=self, user=request.user)
        context["form_submitted"] = True
        from django.template.response import TemplateResponse

        return TemplateResponse(request, self.get_landing_page_template(request), context)


# =================================================================== fragments
class Project(index.Indexed, models.Model):
    STATUS_CHOICES = [("ongoing", "En cours"), ("done", "Achevé"), ("planned", "Planifié")]
    FILTER_LABELS = {"ongoing": "En cours", "done": "Achevés", "planned": "Planifiés"}

    title = models.CharField("Titre", max_length=200)
    image = models.ForeignKey("wagtailimages.Image", verbose_name="Image", null=True, blank=True,
                              on_delete=models.SET_NULL, related_name="+")
    image_alt = models.CharField("Texte alternatif", max_length=200, blank=True)
    domain = models.CharField("Domaine (étiquette)", max_length=80)
    status = models.CharField("Statut", max_length=10, choices=STATUS_CHOICES, default="ongoing")
    location = models.CharField("Lieu", max_length=120, blank=True)
    period = models.CharField("Période", max_length=40, blank=True)
    summary = models.TextField("Résumé")
    home_summary = models.TextField("Résumé court (accueil)", blank=True)
    raised = models.PositiveIntegerField("Montant collecté (USD)", default=0)
    goal = models.PositiveIntegerField("Objectif (USD)", default=0)
    beneficiaries = models.CharField("Bénéficiaires", max_length=60, blank=True, help_text="Ex. 12 500 pers.")
    button_label = models.CharField("Libellé du bouton", max_length=40, default="Soutenir")
    button_page = models.ForeignKey("wagtailcore.Page", verbose_name="Page du bouton", null=True, blank=True,
                                    on_delete=models.SET_NULL, related_name="+")
    button_url = models.CharField("ou adresse du bouton", max_length=255, blank=True)
    sort_order = models.PositiveIntegerField("Ordre", default=0)

    panels = [
        FieldPanel("title"),
        FieldRowPanel([FieldPanel("image"), FieldPanel("image_alt")]),
        FieldRowPanel([FieldPanel("domain"), FieldPanel("status")]),
        FieldRowPanel([FieldPanel("location"), FieldPanel("period"), FieldPanel("beneficiaries")]),
        FieldPanel("summary"),
        FieldPanel("home_summary"),
        FieldRowPanel([FieldPanel("raised"), FieldPanel("goal")]),
        FieldRowPanel([FieldPanel("button_label"), FieldPanel("button_page"), FieldPanel("button_url")]),
        FieldPanel("sort_order"),
    ]
    search_fields = [index.SearchField("title"), index.AutocompleteField("title"), index.SearchField("summary")]

    class Meta:
        ordering = ["sort_order", "id"]
        verbose_name = "Projet"
        verbose_name_plural = "Projets"

    def __str__(self):
        return self.title

    @property
    def percent(self):
        if not self.goal:
            return 0
        return min(100, round(self.raised * 100 / self.goal))

    @property
    def is_funded(self):
        return self.goal and self.raised >= self.goal

    @property
    def button_href(self):
        if self.button_page_id:
            return self.button_page.specific.url
        return self.button_url or "#"

    @property
    def status_class(self):
        return {"done": "card__status--done", "planned": "card__status--plan"}.get(self.status, "")


class Publication(index.Indexed, models.Model):
    CATEGORY_CHOICES = [
        ("report", "Rapports annuels"),
        ("study", "Études & recherches"),
        ("advocacy", "Notes de plaidoyer"),
        ("guide", "Guides de formation"),
    ]
    title = models.CharField("Titre", max_length=200)
    summary = models.TextField("Résumé", blank=True)
    category = models.CharField("Catégorie", max_length=10, choices=CATEGORY_CHOICES, default="report")
    type_label = models.CharField("Type affiché", max_length=60, help_text="Ex. Rapport annuel, Étude")
    cover_small = models.CharField("Couverture : petit texte", max_length=30, default="ASM")
    cover_title = models.CharField("Couverture : titre", max_length=60)
    document = models.ForeignKey("wagtaildocs.Document", verbose_name="Document", null=True, blank=True,
                                 on_delete=models.SET_NULL, related_name="+")
    file_info = models.CharField("Format / taille (si pas de document)", max_length=40, blank=True,
                                 help_text="Calculé automatiquement si un document est joint.")
    sort_order = models.PositiveIntegerField("Ordre", default=0)

    panels = [
        FieldPanel("title"), FieldPanel("summary"),
        FieldRowPanel([FieldPanel("category"), FieldPanel("type_label")]),
        FieldRowPanel([FieldPanel("cover_small"), FieldPanel("cover_title")]),
        FieldRowPanel([FieldPanel("document"), FieldPanel("file_info")]),
        FieldPanel("sort_order"),
    ]
    search_fields = [index.SearchField("title"), index.AutocompleteField("title")]

    class Meta:
        ordering = ["sort_order", "id"]
        verbose_name = "Publication"
        verbose_name_plural = "Publications"

    def __str__(self):
        return self.title

    @property
    def info(self):
        if self.document_id:
            try:
                size = self.document.get_file_size() or 0
            except (OSError, ValueError):
                size = 0
            ext = self.document.file_extension.upper()
            if size:
                return f"{ext} · {size / 1_048_576:.1f} Mo".replace(".", ",")
            return ext
        return self.file_info

    @property
    def href(self):
        return self.document.url if self.document_id else "#"


class Zone(models.Model):
    name = models.CharField("Province / zone", max_length=80)
    cities = models.CharField("Villes", max_length=200, blank=True)
    latitude = models.DecimalField("Latitude", max_digits=9, decimal_places=4)
    longitude = models.DecimalField("Longitude", max_digits=9, decimal_places=4)
    beneficiaries = models.CharField("Bénéficiaires", max_length=40, blank=True, help_text="Ex. 21 000")
    focus = models.CharField("Axes d'intervention", max_length=200, blank=True)
    sort_order = models.PositiveIntegerField("Ordre", default=0)

    panels = [
        FieldRowPanel([FieldPanel("name"), FieldPanel("cities")]),
        FieldRowPanel([FieldPanel("latitude"), FieldPanel("longitude")]),
        FieldRowPanel([FieldPanel("beneficiaries"), FieldPanel("focus")]),
        FieldPanel("sort_order"),
    ]

    class Meta:
        ordering = ["sort_order", "id"]
        verbose_name = "Zone d'intervention"
        verbose_name_plural = "Zones d'intervention"

    def __str__(self):
        return self.name


class NewsletterSubscriber(models.Model):
    email = models.EmailField("E-mail", unique=True)
    created_at = models.DateTimeField("Inscrit le", auto_now_add=True)

    panels = [FieldPanel("email")]

    class Meta:
        ordering = ["-created_at"]
        verbose_name = "Abonné à la lettre"
        verbose_name_plural = "Abonnés à la lettre"

    def __str__(self):
        return self.email
