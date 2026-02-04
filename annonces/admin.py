# annonces/admin.py

from django.contrib import admin
from .models import Patient, Departement, Utilisateur, Reclamation, HistoriqueTraitement

# Enregistrement des modèles pour les rendre disponibles dans l'interface /admin/
admin.site.register(Patient)
admin.site.register(Departement)
admin.site.register(Utilisateur)
admin.site.register(Reclamation)
admin.site.register(HistoriqueTraitement)