import re

from django import template
from django.utils.html import conditional_escape, format_html
from django.utils.safestring import mark_safe

register = template.Library()


@register.simple_tag
def section_attrs(layout, base="section", extra=""):
    """Classes/id d'une section à partir du bloc « Mise en page »."""
    layout = layout or {}
    classes = [base]
    bg = layout.get("background")
    if bg in ("cream", "brown"):
        classes.append(f"section--{bg}")
    if layout.get("spacing") == "tight":
        classes.append("section--tight")
    if extra:
        classes.append(extra)
    html = format_html(' class="{}"', " ".join(classes))
    anchor = (layout.get("anchor") or "").strip()
    style = ""
    if layout.get("spacing") == "no-top":
        style += "padding-top:0;"
    if anchor:
        html += format_html(' id="{}"', anchor)
        style += "scroll-margin-top:140px;"
    if style:
        html += format_html(' style="{}"', style)
    return html


@register.filter
def fr_number(value):
    """48000 → « 48 000 » (espace insécable fine comme sur le site d'origine)."""
    try:
        n = int(value)
    except (TypeError, ValueError):
        return value
    return f"{n:,}".replace(",", " ")


@register.filter
def boldstars(value):
    """**mot** → <b>mot</b>, le reste étant échappé."""
    text = conditional_escape(value or "")
    return mark_safe(re.sub(r"\*\*(.+?)\*\*", r"<b>\1</b>", str(text)))


@register.filter
def delay_class(index, modulo=5):
    """Décalage d'animation reveal-d1…d4 selon la position (forloop.counter0)."""
    try:
        i = int(index) % int(modulo)
    except (TypeError, ValueError):
        return ""
    return f" reveal-d{i}" if i else ""


@register.simple_tag(takes_context=True)
def main_menu(context):
    request = context.get("request")
    site = getattr(request, "_wagtail_site", None)
    from wagtail.models import Site

    site = site or Site.find_for_request(request)
    if not site:
        return []
    root = site.root_page.specific
    current = context.get("page")
    items = [root] + list(root.get_children().live().in_menu().specific())
    menu = []
    for p in items:
        active = bool(current) and (
            current.pk == p.pk or (p.pk != root.pk and current.path.startswith(p.path))
        )
        label = "Accueil" if p.pk == root.pk else p.title
        menu.append({"page": p, "url": p.url, "label": label, "active": active})
    return menu


@register.filter
def svg_icon(name):
    return format_html('<i data-lucide="{}"></i>', name) if name else ""


# ---------------------------------------------------------------- nom de l'organisation
BRAND_FULL = "Africa Services Mission"
BRAND_SHORT = "ASM"
BRAND_FIRST = f"{BRAND_FULL} ({BRAND_SHORT})"
_BRAND_RE = re.compile(r"Africa\s+Services\s+Mission(?:\s*\(\s*ASM\s*\))?|\bASM\b")
_TAG_RE = re.compile(r"(<script\b.*?</script>|<style\b.*?</style>|<[^>]+>)", re.S | re.I)


def apply_brand_rule(html):
    """Dans le texte (hors balises), 1re mention « Africa Services Mission (ASM) », puis « ASM »."""
    seen = [False]

    def repl(_match):
        if seen[0]:
            return BRAND_SHORT
        seen[0] = True
        return BRAND_FIRST

    parts = _TAG_RE.split(str(html))
    for i in range(0, len(parts), 2):  # indices pairs = texte entre les balises
        parts[i] = _BRAND_RE.sub(repl, parts[i])
    return "".join(parts)


class BrandMentionsNode(template.Node):
    def __init__(self, nodelist):
        self.nodelist = nodelist

    def render(self, context):
        return mark_safe(apply_brand_rule(self.nodelist.render(context)))


@register.tag
def brand_mentions(parser, token):
    """{% brand_mentions %}…{% endbrand_mentions %} : règle de mention du nom, par page."""
    nodelist = parser.parse(("endbrand_mentions",))
    parser.delete_first_token()
    return BrandMentionsNode(nodelist)
