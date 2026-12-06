# Africa Services Mission — site web (Wagtail)

Site d'Africa Services Mission (ASM), géré avec [Wagtail](https://wagtail.org) (Django).
*Restaurer les vies et transformer les communautés — Restoring Lives and Transforming Communities.*

Toutes les pages sont modifiables dans l'administration : chaque page est une suite de **sections**
(bandeau, chiffres, image + texte, cartes, projets, actualités, FAQ, appel à l'action…) que l'on peut
modifier, réordonner, ajouter ou supprimer.

## Installation (Windows)

```powershell
python -m venv .venv
.venv\Scripts\pip install -r requirements.txt
.venv\Scripts\python manage.py migrate
.venv\Scripts\python manage.py seed_site          # importe le contenu et les photos d'origine
.venv\Scripts\python manage.py createsuperuser    # compte d'administration
.venv\Scripts\python manage.py runserver
```

- Site : http://127.0.0.1:8000
- Administration : http://127.0.0.1:8000/admin/

`seed_site --reset` supprime et recrée tout le contenu (les modifications faites dans l'admin sont perdues).

## Où modifier quoi dans l'admin

| Élément | Emplacement |
|---|---|
| Textes, photos et sections d'une page | **Pages** → choisir la page → onglet Contenu |
| Ordre et libellés du menu principal | **Pages** : ordre des pages sous « Accueil » + case « Afficher dans les menus » (onglet Promotion) |
| Téléphone, e-mail, adresse, réseaux, slogans, colonnes du pied de page | **Paramètres → Site ASM** |
| Projets (cartes, montants collectés, statut) | **Contenus du site → Projets** |
| Publications (fichiers PDF à télécharger) | **Contenus du site → Publications** (+ **Documents**) |
| Zones de la carte | **Contenus du site → Zones de la carte** |
| Actualités | **Pages → Actualités** → ajouter une page enfant « Actualité » |
| Messages reçus (Contact, S'impliquer) | **Formulaires** |
| Abonnés à la lettre | **Contenus du site → Abonnés newsletter** |

Les champs des formulaires Contact et S'impliquer se modifient sur la page elle-même. Pour recevoir chaque
message par e-mail, renseigner l'adresse de destination dans le bloc « Notification par e-mail » et
configurer un serveur SMTP (variables `DJANGO_EMAIL_BACKEND`, etc. ; par défaut les e-mails s'affichent dans
la console).

## Structure

| Chemin | Rôle |
|---|---|
| `asm/settings/` | Réglages Django (`dev` par défaut, `production` pour la mise en ligne) |
| `core/models.py` | Pages (Accueil, Contenu, Formulaire, Actualités), paramètres du site, projets, publications, zones |
| `core/blocks.py` | Sections disponibles dans l'éditeur |
| `core/templates/blocks/` | Rendu HTML de chaque section |
| `core/management/commands/seed_site.py` | Import du contenu d'origine |
| `core/wagtail_hooks.py` | Thème de l'admin, menu « Contenus du site » |
| `templates/` | Gabarit général, en-tête, pied de page, pages d'erreur |
| `templates/wagtailadmin/` | Habillage ASM de l'administration (connexion, logo, titre) |
| `assets/` | Fichiers statiques : CSS, JS, photos d'origine, thème de l'admin (`assets/admin/admin.css`) |

## Mise en ligne

Le site a besoin d'un serveur Python (il n'est plus compatible avec GitHub Pages). Variables à définir :
`DJANGO_SETTINGS_MODULE=asm.settings.production`, `DJANGO_SECRET_KEY`, `DJANGO_ALLOWED_HOSTS`,
`DJANGO_CSRF_TRUSTED_ORIGINS`, `WAGTAILADMIN_BASE_URL`. Puis `python manage.py collectstatic`.
Les fichiers envoyés par l'admin (photos, documents) sont stockés dans `media/`.

## Photos

Photos d'illustration issues de Wikimedia Commons, sous licences libres (CC BY, CC BY-SA, CC0) :
voir la page « Crédits photos ».
