from django.db import models
from django.utils import timezone
from django.contrib.auth.models import User


# ===============================================
# CHOIX DE CHAMPS
# ===============================================

STATUS_CHOICES = [
    ('OUVERTE', 'Ouverte'),
    ('EN_COURS', 'En cours de traitement'),
    ('CLOTUREE', 'Clôturée (Résolue)'),
    ('REJETEE', 'Rejetée (Non fondée)'),
]

PRIORITY_CHOICES = [
    ('BASSE', 'Basse'),
    ('NORMALE', 'Normale'),
    ('URGENTE', 'Urgente'),
]

TYPE_RECLAMATION_CHOICES = [
    ('SOINS', 'Qualité des Soins'),
    ('PERSONNEL', 'Comportement du Personnel'),
    ('FACTURATION', 'Problèmes de Facturation'),
    ('INFRASTRUCTURES', 'Environnement/Infrastructure'),
    ('AUTRE', 'Autre'),
]


# ===============================================
# 1. Modèle Département (DOIT ÊTRE EN PREMIER)
# ===============================================
class Departement(models.Model):
    nom_departement = models.CharField(max_length=100, unique=True)
    chef_departement = models.ForeignKey(
        'Utilisateur',  # Référence string pour éviter problème d'ordre
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='departements_diriges'
    )

    def __str__(self):
        return self.nom_departement


# ===============================================
# 2. Modèle Utilisateur (Personnel)
# ===============================================
class Utilisateur(models.Model):
    nom = models.CharField(max_length=100)
    prenom = models.CharField(max_length=100)
    role = models.CharField(max_length=50)  # ADMIN, AGENT_QUALITE, MEDECIN, etc.
    email = models.EmailField(unique=True)

    departement = models.ForeignKey(
        Departement,
        on_delete=models.SET_NULL,
        null=True,
        blank=True
    )

    def __str__(self):
        return f"{self.role} : {self.prenom} {self.nom}"


# ===============================================
# 3. Modèle Patient (MAINTENANT Departement EXISTE)
# ===============================================
class Patient(models.Model):
    nom = models.CharField(max_length=100)
    prenom = models.CharField(max_length=100)
    email = models.EmailField()
    telephone = models.CharField(max_length=20)
    date_naissance = models.DateField(blank=True, null=True)
    
    # Date d'inscription
    date_inscription = models.DateTimeField(
        default=timezone.now,
        verbose_name="Date d'inscription"
    )
    
    # ✅ NOUVEAU CHAMP : Département du patient
    departement = models.ForeignKey(
        Departement,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='patients',
        verbose_name="Département de suivi"
    )

    class Meta:
        unique_together = ('nom', 'prenom', 'telephone')
        verbose_name = "Patient"
        verbose_name_plural = "Patients"

    def __str__(self):
        return f"{self.nom} {self.prenom}"
    
    def get_full_name(self):
        return f"{self.prenom} {self.nom}"


# ===============================================
# 4. Liaison compte Django (User) ↔ Patient
# ===============================================
class ProfilPatient(models.Model):
    """
    Permet à un patient d'avoir un compte Django (login/mot de passe)
    Tout en gardant le modèle Patient séparé
    """
    user = models.OneToOneField(
        User,
        on_delete=models.CASCADE,
        related_name='profil_patient'
    )
    patient = models.OneToOneField(
        Patient,
        on_delete=models.CASCADE,
        related_name='compte_django'
    )

    def __str__(self):
        return f"Compte Django de {self.patient}"


# ===============================================
# 5. Modèle Réclamation
# ===============================================
class Reclamation(models.Model):
    patient = models.ForeignKey(
        Patient,
        on_delete=models.CASCADE,
        related_name='reclamations'
    )
    departement_cible = models.ForeignKey(
        Departement,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='reclamations_recues'
    )
    agent_affecte = models.ForeignKey(
        Utilisateur,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='reclamations_gerees'
    )

    type_reclamation = models.CharField(max_length=50, choices=TYPE_RECLAMATION_CHOICES)
    titre = models.CharField(max_length=255)
    description = models.TextField()

    date_soumission = models.DateTimeField(auto_now_add=True)
    statut = models.CharField(max_length=50, choices=STATUS_CHOICES, default='OUVERTE')
    priorite = models.CharField(max_length=20, choices=PRIORITY_CHOICES, default='NORMALE')
    date_resolution = models.DateTimeField(null=True, blank=True, verbose_name="Date de résolution")

    reponse = models.TextField(null=True, blank=True, verbose_name="Réponse de l'hôpital")
    date_reponse = models.DateTimeField(null=True, blank=True)

    class Meta:
        ordering = ['-date_soumission']
        verbose_name = "Réclamation"
        verbose_name_plural = "Réclamations"

    def __str__(self):
        return f"Réc. #{self.id} - {self.titre} ({self.get_statut_display()})"

    def save(self, *args, **kwargs):
        statuts_terminaux = ['CLOTUREE', 'REJETEE']
        if self.statut in statuts_terminaux and not self.date_resolution:
            self.date_resolution = timezone.now()
        super().save(*args, **kwargs)


# ===============================================
# 6. Modèle Prédiction IA
# ===============================================
class PredictionIA(models.Model):
    """Stocke les prédictions de l'IA pour comparaison avec décisions humaines"""
    reclamation = models.OneToOneField(Reclamation, on_delete=models.CASCADE, related_name='prediction_ia')
    
    # Prédictions IA
    type_predit = models.CharField(max_length=100, verbose_name="Type prédit par IA")
    priorite_predite = models.CharField(max_length=20, verbose_name="Priorité prédite par IA")
    
    # Confiance du modèle
    confiance_type = models.FloatField(verbose_name="Confiance type (%)", default=0.0)
    confiance_priorite = models.FloatField(verbose_name="Confiance priorité (%)", default=0.0)
    
    # Décision humaine (actuelle dans Reclamation)
    type_reel = models.CharField(max_length=100, verbose_name="Type réel (humain)")
    priorite_reelle = models.CharField(max_length=20, verbose_name="Priorité réelle (humain)")
    
    # Accord IA vs Humain
    accord_type = models.BooleanField(default=False, verbose_name="IA = Humain (type)")
    accord_priorite = models.BooleanField(default=False, verbose_name="IA = Humain (priorité)")
    
    date_prediction = models.DateTimeField(auto_now_add=True)
    
    class Meta:
        verbose_name = "Prédiction IA"
        verbose_name_plural = "Prédictions IA"
    
    def __str__(self):
        return f"Prédiction #{self.reclamation.id}"


# ===============================================
# 7. Modèle Historique des traitements
# ===============================================
class HistoriqueTraitement(models.Model):
    reclamation = models.ForeignKey(
        Reclamation,
        on_delete=models.CASCADE,
        related_name='historique'
    )
    utilisateur = models.ForeignKey(
        Utilisateur,
        on_delete=models.SET_NULL,
        null=True,
        blank=True
    )
    date_modification = models.DateTimeField(auto_now_add=True)
    commentaire = models.TextField()
    nouveau_statut = models.CharField(
        max_length=50,
        choices=STATUS_CHOICES,
        null=True,
        blank=True
    )

    class Meta:
        verbose_name_plural = "Historique des traitements"
        ordering = ['date_modification']

    def __str__(self):
        user = self.utilisateur.prenom + " " + self.utilisateur.nom if self.utilisateur else "Système"
        return f"{user} → Réc. {self.reclamation.id} ({self.date_modification.strftime('%d/%m/%Y %H:%M')})"