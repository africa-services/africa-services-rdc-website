"""Renomme « Africa Services RDC / AFSRDC » en « Africa Services Mission / ASM » dans
le contenu déjà en base, sans toucher aux autres modifications faites dans l'admin.

Dans le contenu de chaque page, la 1re mention devient « Africa Services Mission (ASM) »
et les suivantes « ASM » (le gabarit applique aussi cette règle à l'affichage).
Les métadonnées (titre SEO, description) gardent le nom complet. Commande idempotente.
"""
import re

from django.core.management.base import BaseCommand
from django.db import transaction
from wagtail.models import Collection, Page, Site

from core.models import Publication, SiteSettings
from core.templatetags.site_tags import BRAND_FIRST, BRAND_FULL, BRAND_SHORT

OLD = [
    (re.compile(r"Africa Services RDC\s*\(AFSRDC\)"), BRAND_FIRST),
    (re.compile(r"Africa Services RDC"), BRAND_FULL),
    (re.compile(r"\bAFSRDC\b"), BRAND_SHORT),
]
MENTION = re.compile(r"Africa\s+Services\s+Mission(?:\s*\(\s*ASM\s*\))?|\bASM\b")
TAG = re.compile(r"(<[^>]+>)")


def rename(text):
    for rx, new in OLD:
        text = rx.sub(new, text)
    return text


class Mentions:
    """Applique « 1re mention complète, puis ASM » sur une suite de textes d'une même page."""

    def __init__(self):
        self.seen = False

    def _repl(self, _m):
        if self.seen:
            return BRAND_SHORT
        self.seen = True
        return BRAND_FIRST

    def text(self, value):
        value = rename(value)
        parts = TAG.split(value)
        for i in range(0, len(parts), 2):
            parts[i] = MENTION.sub(self._repl, parts[i])
        return "".join(parts)

    def walk(self, data):
        if isinstance(data, str):
            return self.text(data)
        if isinstance(data, list):
            return [self.walk(x) for x in data]
        if isinstance(data, dict):
            return {k: (v if k in ("type", "id") else self.walk(v)) for k, v in data.items()}
        return data


class Command(BaseCommand):
    help = "Renomme AFSRDC en ASM (Africa Services Mission) dans le contenu existant."

    @transaction.atomic
    def handle(self, *args, **options):
        changed = 0
        for page in Page.objects.filter(depth__gte=2).specific():
            before = {}
            m = Mentions()
            # métadonnées : nom complet conservé
            for f in ("seo_title", "search_description"):
                before[f] = getattr(page, f)
                setattr(page, f, rename(getattr(page, f) or ""))
            # contenu, dans l'ordre d'affichage
            fields = ["title", "summary", "body", "aside", "form_eyebrow", "form_title", "form_intro",
                      "consent_text", "thank_you_text", "after_body", "extra"]
            for f in fields:
                if not hasattr(page, f):
                    continue
                value = getattr(page, f)
                if hasattr(value, "raw_data"):
                    raw = list(value.raw_data)
                    before[f] = raw
                    new = m.walk(raw)
                    if new != raw:
                        setattr(page, f, new)
                elif isinstance(value, str):
                    before[f] = value
                    if f == "title":
                        setattr(page, f, rename(value))  # le titre seul reste court
                    else:
                        setattr(page, f, m.text(value))
            after = {f: (list(getattr(page, f).raw_data) if hasattr(getattr(page, f), "raw_data") else getattr(page, f))
                     for f in before}
            if after != before:
                page.save_revision().publish()
                changed += 1
                self.stdout.write(f"  page mise à jour : {page.title}")

        s = SiteSettings.objects.first()
        if s:
            s.name, s.short_name, s.logo_subtitle = BRAND_FULL, BRAND_SHORT, ""
            s.footer_about = rename(s.footer_about)
            s.save()
        for p in Publication.objects.all():
            if p.cover_small != rename(p.cover_small):
                p.cover_small = rename(p.cover_small)
                p.save()
        Site.objects.filter(site_name__in=["Africa Services RDC", "AFSRDC"]).update(site_name=BRAND_FULL)
        Collection.objects.filter(name="Photos AFSRDC").update(name="Photos ASM")
        self.stdout.write(self.style.SUCCESS(f"{changed} page(s) mise(s) à jour, paramètres renommés."))
