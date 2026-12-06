from django.templatetags.static import static
from django.utils.html import format_html
from wagtail import hooks
from wagtail.admin.wagtail_hooks import SettingsMenuItem
from wagtail.snippets.models import register_snippet
from wagtail.snippets.views.snippets import SnippetViewSet, SnippetViewSetGroup

from .models import NewsletterSubscriber, Project, Publication, Zone


# ---------------------------------------------------------------- habillage de l'admin
# Le thème « système » de l'admin bascule en couleurs sombres quand Windows/macOS est
# en mode sombre, ce qui rend le texte gris clair sur nos fonds clairs. On le ramène
# au thème clair (avant l'affichage, donc sans flash) ; un choix « sombre » explicite
# dans le compte reste respecté.
FORCE_LIGHT_THEME_JS = (
    "<script>(function(){var h=document.documentElement;"
    "if(h.classList.contains('w-theme-system')){h.classList.replace('w-theme-system','w-theme-light');"
    "var m=document.querySelector('meta[name=color-scheme]');if(m){m.setAttribute('content','light');}}})();</script>"
)


@hooks.register("insert_global_admin_css")
def asm_admin_css():
    return format_html(
        FORCE_LIGHT_THEME_JS.replace("{", "{{").replace("}", "}}") +
        '<link rel="preconnect" href="https://fonts.googleapis.com">'
        '<link rel="stylesheet" href="https://fonts.googleapis.com/css2?family=Archivo:wght@500;600;700;800&family=Inter:wght@400;500;600;700&display=swap">'
        '<link rel="stylesheet" href="{}">',
        static("admin/admin.css"),
    )


class AsmSettingsMenuItem(SettingsMenuItem):
    """Menu « Paramètres » sans la mention « Wagtail vX.Y » en bas du sous-menu."""

    def render_component(self, request):
        component = super().render_component(request)
        component.footer_text = "Africa Services Mission"
        return component


@hooks.register("construct_main_menu")
def rebrand_main_menu(request, menu_items):
    # Le menu « Aide » renvoie vers la documentation et les nouveautés de Wagtail.
    menu_items[:] = [item for item in menu_items if item.name != "help"]
    for item in menu_items:
        if isinstance(item, SettingsMenuItem) and not isinstance(item, AsmSettingsMenuItem):
            item.__class__ = AsmSettingsMenuItem


@hooks.register("construct_homepage_panels")
def hide_upgrade_panels(request, panels):
    panels[:] = [p for p in panels if p.__class__.__name__ not in {"UpgradeNotificationPanel", "WhatsNewInWagtailVersionPanel"}]


# ---------------------------------------------------------------- contenus du site
class ProjectViewSet(SnippetViewSet):
    model = Project
    icon = "folder-open-inverse"
    menu_label = "Projets"
    list_display = ["title", "domain", "status", "location", "percent"]
    list_filter = ["status"]
    search_fields = ["title"]


class PublicationViewSet(SnippetViewSet):
    model = Publication
    icon = "doc-full"
    menu_label = "Publications"
    list_display = ["title", "type_label", "category"]
    list_filter = ["category"]


class ZoneViewSet(SnippetViewSet):
    model = Zone
    icon = "site"
    menu_label = "Zones de la carte"
    list_display = ["name", "cities", "beneficiaries"]


class SubscriberViewSet(SnippetViewSet):
    model = NewsletterSubscriber
    icon = "mail"
    menu_label = "Abonnés newsletter"
    list_display = ["email", "created_at"]
    search_fields = ["email"]


class SiteContentGroup(SnippetViewSetGroup):
    menu_label = "Contenus du site"
    menu_icon = "folder-inverse"
    menu_order = 150
    items = (ProjectViewSet, PublicationViewSet, ZoneViewSet, SubscriberViewSet)


register_snippet(SiteContentGroup)
