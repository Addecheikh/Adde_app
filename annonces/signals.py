# annonces/signals.py

from django.db.models.signals import post_save, pre_save
from django.dispatch import receiver
from .models import Reclamation
from .whatsapp_utils import envoyer_sms_notification, generer_message_notification
import logging

logger = logging.getLogger(__name__)


@receiver(pre_save, sender=Reclamation)
def detecter_changement_statut(sender, instance, **kwargs):
    """
    Signal déclenché AVANT la sauvegarde d'une réclamation.
    Stocke l'ancien statut pour comparaison après sauvegarde.
    """
    if instance.pk:  # Si la réclamation existe déjà (pas une création)
        try:
            ancienne_reclamation = Reclamation.objects.get(pk=instance.pk)
            instance._ancien_statut = ancienne_reclamation.statut
        except Reclamation.DoesNotExist:
            instance._ancien_statut = None
    else:
        instance._ancien_statut = None


@receiver(post_save, sender=Reclamation)
def notifier_patient_changement_statut(sender, instance, created, **kwargs):
    """
    Signal déclenché APRÈS la sauvegarde d'une réclamation.
    Envoie un SMS au patient si le statut a changé.
    
    Args:
        sender: Le modèle Reclamation
        instance: L'instance de la réclamation sauvegardée
        created: True si c'est une nouvelle réclamation, False si modification
        **kwargs: Arguments supplémentaires
    """
    
    # Vérifier que le patient a un numéro de téléphone
    if not instance.patient or not instance.patient.telephone:
        logger.warning(f"Réclamation #{instance.id}: Patient sans numéro de téléphone")
        return
    
    # Cas 1: Nouvelle réclamation créée
    if created:
        message = generer_message_notification(instance, 'OUVERTE')
        envoyer_sms_notification(instance.patient.telephone, message)
        logger.info(f"SMS envoyé pour nouvelle réclamation #{instance.id}")
        return
    
    # Cas 2: Modification d'une réclamation existante
    ancien_statut = getattr(instance, '_ancien_statut', None)
    nouveau_statut = instance.statut
    
    # Si le statut a changé
    if ancien_statut and ancien_statut != nouveau_statut:
        
        # Liste des statuts qui déclenchent une notification
        statuts_notifiables = ['EN_COURS', 'CLOTUREE', 'REJETEE']
        
        if nouveau_statut in statuts_notifiables:
            message = generer_message_notification(instance, nouveau_statut)
            resultat = envoyer_sms_notification(instance.patient.telephone, message)
            
            if resultat:
                logger.info(
                    f"✅ SMS envoyé pour réclamation #{instance.id}: "
                    f"{ancien_statut} → {nouveau_statut}"
                )
            else:
                logger.error(
                    f"❌ Échec SMS pour réclamation #{instance.id}: "
                    f"{ancien_statut} → {nouveau_statut}"
                )
        else:
            logger.debug(
                f"Changement de statut sans notification: "
                f"#{instance.id} ({ancien_statut} → {nouveau_statut})"
            )


@receiver(post_save, sender=Reclamation)
def notifier_clôture_specifique(sender, instance, **kwargs):
    """
    Signal spécifique pour les clôtures de réclamations.
    Peut être utilisé pour des actions supplémentaires lors de la clôture.
    """
    ancien_statut = getattr(instance, '_ancien_statut', None)
    
    if ancien_statut and ancien_statut != 'CLOTUREE' and instance.statut == 'CLOTUREE':
        # Actions supplémentaires lors de la clôture
        logger.info(f"🔒 Réclamation #{instance.id} clôturée - Patient notifié")
        
        # Vous pouvez ajouter d'autres actions ici:
        # - Envoyer un email de confirmation
        # - Créer une notification dans l'interface
        # - Mettre à jour des statistiques
        # - Archiver automatiquement
        pass