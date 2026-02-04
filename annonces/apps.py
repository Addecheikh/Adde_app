from django.apps import AppConfig


class AnnoncesConfig(AppConfig):
    default_auto_field = 'django.db.models.BigAutoField'
    name = 'annonces'

    def ready(self):
        """
        Méthode appelée quand l'application est prête.
        Importe les signals pour les activer.
        """
        try:
            import annonces.signals  # Active les signals de notification SMS
        except ImportError:
            pass