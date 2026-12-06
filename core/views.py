from django.core.exceptions import ValidationError
from django.core.validators import validate_email
from django.http import JsonResponse
from django.views.decorators.http import require_POST

from .models import NewsletterSubscriber


@require_POST
def newsletter_subscribe(request):
    email = (request.POST.get("email") or "").strip().lower()
    try:
        validate_email(email)
    except ValidationError:
        return JsonResponse({"ok": False, "error": "Adresse e-mail invalide."}, status=400)
    NewsletterSubscriber.objects.get_or_create(email=email)
    return JsonResponse({"ok": True})
