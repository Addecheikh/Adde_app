from pathlib import Path

# Chemin de base
BASE_DIR = Path(__file__).resolve().parent.parent

# =============================================================
# Paramètres de sécurité et de débogage
# =============================================================
SECRET_KEY = 'django-insecure-9i4s3y=#h7a2mvrpema+8201c+s+ukifu_uj^kn(_y=ykk)pyz'
DEBUG = True

# 🚨 CORRECTION CRUCIALE : Ajout de l'hôte local pour le développement
ALLOWED_HOSTS = ['127.0.0.1', 'localhost'] 

# =============================================================
# Applications installées
# =============================================================
INSTALLED_APPS = [
    'django.contrib.admin',
    'django.contrib.auth',
    'django.contrib.contenttypes',
    'django.contrib.sessions',
    'django.contrib.messages',
    'django.contrib.staticfiles',
    'widget_tweaks',
    'rest_framework',
    'corsheaders',
    
    # Votre application de gestion des réclamations
    'annonces.apps.AnnoncesConfig',
]

# Middleware
MIDDLEWARE = [
    'corsheaders.middleware.CorsMiddleware',  # ← DOIT ÊTRE EN PREMIER
    'django.middleware.security.SecurityMiddleware',
    'django.contrib.sessions.middleware.SessionMiddleware',
    'django.middleware.common.CommonMiddleware',
    'django.middleware.csrf.CsrfViewMiddleware',
    'django.contrib.auth.middleware.AuthenticationMiddleware',
    'django.contrib.messages.middleware.MessageMiddleware',
    'django.middleware.clickjacking.XFrameOptionsMiddleware',
    
    'annonces.middleware.SecureNavigationMiddleware',
]

# URL root
ROOT_URLCONF = 'Adde_app.urls'

# Templates
TEMPLATES = [
    {
        'BACKEND': 'django.template.backends.django.DjangoTemplates',
        'DIRS': [BASE_DIR / 'templates'], 
        'APP_DIRS': True, 
        'OPTIONS': {
            'context_processors': [
                'django.template.context_processors.debug',
                'django.template.context_processors.request',
                'django.contrib.auth.context_processors.auth',
                'django.contrib.messages.context_processors.messages',
            ],
        },
    },
]

# WSGI
WSGI_APPLICATION = 'Adde_app.wsgi.application'

# =============================================================
# 💾 Configuration PostgreSQL
# =============================================================
DATABASES = {
    'default': {
        'ENGINE': 'django.db.backends.postgresql',
        'NAME': 'SGRH',
        'USER': 'postgres',
        'PASSWORD': '1234',
        'HOST': 'localhost',         
        'PORT': '5432',              
    }
}

# Validation des mots de passe
AUTH_PASSWORD_VALIDATORS = [
    {
        'NAME': 'django.contrib.auth.password_validation.UserAttributeSimilarityValidator',
    },
    {
        'NAME': 'django.contrib.auth.password_validation.MinimumLengthValidator',
    },
    {
        'NAME': 'django.contrib.auth.password_validation.CommonPasswordValidator',
    },
    {
        'NAME': 'django.contrib.auth.password_validation.NumericPasswordValidator',
    },
]

# Langue et fuseau
LANGUAGE_CODE = 'fr-fr'
TIME_ZONE = 'UTC'
USE_I18N = True
USE_L10N = True
USE_TZ = True

# Fichiers statiques
STATIC_URL = '/static/'
STATICFILES_DIRS = [BASE_DIR / 'static']

# Fichiers médias (images, uploads)
MEDIA_URL = '/media/'
MEDIA_ROOT = BASE_DIR / 'media'

# Paramètres par défaut
DEFAULT_AUTO_FIELD = 'django.db.models.BigAutoField'


# ============================================
# 🔐 CONFIGURATION DE SÉCURITÉ
# ============================================

# 1. URLs de redirection pour l'authentification
LOGIN_URL = '/reclamations/connexion/'
LOGIN_REDIRECT_URL = '/reclamations/tableau-de-bord/'
LOGOUT_REDIRECT_URL = '/reclamations/connexion/'

# 2. Configuration des sessions
SESSION_COOKIE_AGE = 3600  # 1 heure (3600 secondes)
SESSION_SAVE_EVERY_REQUEST = True  # Renouvelle la session à chaque requête
SESSION_EXPIRE_AT_BROWSER_CLOSE = True  # Session expire à la fermeture du navigateur

# 3. Sécurité des cookies de session
SESSION_COOKIE_SECURE = False  # ⚠️ Mettre True en PRODUCTION avec HTTPS

# 4. Sécurité CSRF
CSRF_COOKIE_SECURE = False  # ⚠️ Mettre True en PRODUCTION avec HTTPS

# 5. Protection contre le clickjacking
X_FRAME_OPTIONS = 'DENY'

# 6. Protection XSS
SECURE_BROWSER_XSS_FILTER = True
SECURE_CONTENT_TYPE_NOSNIFF = True

# 7. Configuration du cache (désactivé pour les pages sensibles)
CACHES = {
    'default': {
        'BACKEND': 'django.core.cache.backends.locmem.LocMemCache',
        'LOCATION': 'unique-snowflake',
    }
}

# 8. Logging (pour déboguer les problèmes de session)
LOGGING = {
    'version': 1,
    'disable_existing_loggers': False,
    'handlers': {
        'console': {
            'class': 'logging.StreamHandler',
        },
    },
    'loggers': {
        'django.security': {
            'handlers': ['console'],
            'level': 'INFO',
        },
    },
}


# ============================================
# ⚠️ CONFIGURATION POUR LA PRODUCTION (HTTPS)
# À ACTIVER UNIQUEMENT EN PRODUCTION
# ============================================
# Décommentez ces lignes UNIQUEMENT quand vous déployez avec HTTPS :

# SECURE_SSL_REDIRECT = True  # Force HTTPS
# SESSION_COOKIE_SECURE = True
# CSRF_COOKIE_SECURE = True
# SECURE_HSTS_SECONDS = 31536000  # 1 an
# SECURE_HSTS_INCLUDE_SUBDOMAINS = True
# SECURE_HSTS_PRELOAD = True


# ============================================
# CONFIGURATION SMS TWILIO
# ============================================

SMS_BACKEND = 'twilio'  # 'console' pour tester, 'twilio' pour production

# Informations Twilio
TWILIO_ACCOUNT_SID = 'AC009201890ddc0a06c16563601a2c118a'
TWILIO_AUTH_TOKEN = 'a7655355859c63244dc3008fbf4e0253'
TWILIO_MESSAGING_SERVICE_SID = 'MG28f239fccd181dc21764108ceee8acb5'

# ============================================
# CONFIGURATION WHATSAPP
# ============================================

# WhatsApp Configuration
WHATSAPP_ENABLED = True  # Active/désactive WhatsApp
WHATSAPP_FROM_NUMBER = 'whatsapp:+14155238886'  # Sandbox Twilio
WHATSAPP_SANDBOX = True  # Mode sandbox (limité à 5 numéros)

# Optionnel : Activer/désactiver le fallback SMS
SMS_FALLBACK_ENABLED = True  # Si WhatsApp échoue, essayer SMSs


# ============================================
# CONFIGURATION CORS POUR FLUTTER WEB
# ============================================

# Pour développement - accepte toutes les origines localhost
CORS_ALLOW_ALL_ORIGINS = True  # ⚠️ TEMPORAIRE - À sécuriser en production

# IMPORTANT: Active les credentials (cookies)
CORS_ALLOW_CREDENTIALS = True

CORS_ALLOW_METHODS = [
    'DELETE',
    'GET',
    'OPTIONS',
    'PATCH',
    'POST',
    'PUT',
]

CORS_ALLOW_HEADERS = [
    'accept',
    'accept-encoding',
    'authorization',
    'content-type',
    'dnt',
    'origin',
    'user-agent',
    'x-csrftoken',
    'x-requested-with',
    'cookie',
]

# Expose les headers de cookie
CORS_EXPOSE_HEADERS = ['set-cookie']

# ============================================
# CONFIGURATION REST FRAMEWORK
# ============================================

REST_FRAMEWORK = {
    'DEFAULT_AUTHENTICATION_CLASSES': [
        'rest_framework.authentication.SessionAuthentication',
    ],
    'DEFAULT_PERMISSION_CLASSES': [
        'rest_framework.permissions.IsAuthenticatedOrReadOnly',
    ],
    'DEFAULT_PAGINATION_CLASS': 'rest_framework.pagination.PageNumberPagination',
    'PAGE_SIZE': 20,
    'DATETIME_FORMAT': '%Y-%m-%d %H:%M:%S',
}

# ============================================
# COOKIES POUR FLUTTER WEB (CROSS-ORIGIN)
# ============================================

# Configuration des cookies de session
SESSION_COOKIE_SAMESITE = None  # Permet cross-origin
SESSION_COOKIE_HTTPONLY = False  # False pour Flutter Web
SESSION_COOKIE_DOMAIN = None

# Configuration des cookies CSRF
CSRF_COOKIE_SAMESITE = None
CSRF_COOKIE_HTTPONLY = False

# Origines de confiance pour CSRF
CSRF_TRUSTED_ORIGINS = [
    'http://localhost',
    'http://127.0.0.1',
]