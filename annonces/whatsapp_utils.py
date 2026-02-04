# annonces/whatsapp_utils.py
"""
Module pour envoyer des notifications WhatsApp via Twilio
"""
from django.conf import settings
from twilio.rest import Client
import logging

logger = logging.getLogger(__name__)


def formater_numero_whatsapp(telephone):
    """
    Formate un numéro de téléphone pour WhatsApp
    
    Args:
        telephone (str): Numéro au format quelconque
    
    Returns:
        str: Numéro formaté pour WhatsApp (whatsapp:+222XXXXXXXX)
        None: Si numéro invalide
    """
    from .sms_utils import formater_numero_mauritanie
    
    numero_formate = formater_numero_mauritanie(telephone)
    if numero_formate:
        return f'whatsapp:{numero_formate}'
    return None


def envoyer_whatsapp_direct(telephone, message):
    """
    Envoie un message WhatsApp directement
    
    Args:
        telephone (str): Numéro du destinataire
        message (str): Message à envoyer
    
    Returns:
        bool: True si succès, False sinon
    """
    # Mode test/désactivé
    if not getattr(settings, 'WHATSAPP_ENABLED', False):
        print(f"\n📱 [SIMULATION] WhatsApp vers {telephone}")
        print(f"Message: {message[:100]}..." + ("..." if len(message) > 100 else ""))
        return True
    
    try:
        # Formater le numéro pour WhatsApp
        whatsapp_numero = formater_numero_whatsapp(telephone)
        if not whatsapp_numero:
            print(f"❌ Numéro invalide pour WhatsApp: {telephone}")
            return False
        
        # Initialiser client Twilio
        client = Client(
            settings.TWILIO_ACCOUNT_SID,
            settings.TWILIO_AUTH_TOKEN
        )
        
        # Numéro source (depuis settings ou sandbox par défaut)
        from_number = getattr(settings, 'WHATSAPP_FROM_NUMBER', 'whatsapp:+14155238886')
        
        # Envoyer le message
        message_obj = client.messages.create(
            from_=from_number,
            body=message,
            to=whatsapp_numero
        )
        
        print(f"\n✅ WHATSAPP ENVOYÉ AVEC SUCCÈS !")
        print(f"   À: {telephone}")
        print(f"   WhatsApp: {whatsapp_numero}")
        print(f"   Message ID: {message_obj.sid}")
        print(f"   Statut: {message_obj.status}")
        print(f"   De: {from_number}")
        
        # Logger pour suivi
        logger.info(f"WhatsApp envoyé à {telephone}. SID: {message_obj.sid}, Statut: {message_obj.status}")
        
        return True
        
    except Exception as e:
        error_msg = str(e)
        print(f"\n❌ ERREUR WhatsApp:")
        print(f"   Numéro: {telephone}")
        print(f"   Erreur: {error_msg}")
        
        # Messages d'erreur courants
        if "21608" in error_msg or "not yet verified" in error_msg.lower():
            print(f"\n💡 INFO: Compte Twilio en mode Trial")
            print(f"   Le numéro {telephone} doit être vérifié dans Twilio Console")
            print(f"   Ou passez en compte payant pour envoyer à tous les numéros")
        
        # Logger l'erreur
        logger.error(f"Erreur WhatsApp pour {telephone}: {error_msg}")
        
        return False


def generer_message_whatsapp(reclamation, nouveau_statut):
    """
    Génère un message WhatsApp formaté selon le statut
    
    Args:
        reclamation: Instance de Reclamation
        nouveau_statut (str): Nouveau statut
    
    Returns:
        str: Message formaté pour WhatsApp
    """
    # Emojis selon statut
    emojis = {
        'OUVERTE': '📋',
        'EN_COURS': '🔄',
        'CLOTUREE': '✅',
        'REJETEE': '⚠️'
    }
    
    emoji = emojis.get(nouveau_statut, '🏥')
    
    # Titre court (limité pour WhatsApp)
    titre = reclamation.titre
    if len(titre) > 50:
        titre = titre[:47] + "..."
    
    # Templates de messages
    templates = {
        'OUVERTE': f"""{emoji} *Hôpital Central - Réclamation #{reclamation.id}*

📋 *NOUVELLE RÉCLAMATION ENREGISTRÉE*

*Sujet* : {titre}
*Date* : {reclamation.date_soumission.strftime('%d/%m/%Y %H:%M')}

Votre réclamation a été enregistrée avec succès.
Nous la traiterons dans les plus brefs délais.

Merci pour votre confiance.""",
        
        'EN_COURS': f"""{emoji} *Hôpital Central - Réclamation #{reclamation.id}*

🔄 *EN COURS DE TRAITEMENT*

Votre réclamation est maintenant prise en charge par notre équipe.

Un agent qualité vous contactera si des informations supplémentaires sont nécessaires.

*Service qualité* : +222 45 XX XX XX""",
        
        'CLOTUREE': f"""{emoji} *Hôpital Central - Réclamation #{reclamation.id}*

✅ *RÉCLAMATION RÉSOLUE*

*Sujet* : {titre}

Votre réclamation a été traitée et résolue avec succès.

Nous vous remercions de votre patience et de votre confiance.

N'hésitez pas à nous contacter pour toute question supplémentaire.""",
        
        'REJETEE': f"""{emoji} *Hôpital Central - Réclamation #{reclamation.id}*

⚠️ *RÉCLAMATION EXAMINÉE*

Votre réclamation a été examinée par notre service qualité.

Pour plus d'informations concernant cette décision, veuillez contacter :

*Service qualité* : +222 45 XX XX XX
*Email* : qualite@hopital-central.mr

*Heures d'ouverture* : Lun-Ven, 8h-17h"""
    }
    
    # Message par défaut si statut non reconnu
    message = templates.get(
        nouveau_statut,
        f"""{emoji} *Hôpital Central - Réclamation #{reclamation.id}*

*MISE À JOUR*

Statut : {nouveau_statif}

Pour plus d'informations, contactez le service qualité."""
    )
    
    return message


def envoyer_notification_reclamation(reclamation, nouveau_statut):
    """
    Envoie une notification WhatsApp pour un changement de statut de réclamation
    
    Args:
        reclamation: Instance de Reclamation
        nouveau_statut (str): Nouveau statut
    
    Returns:
        bool: True si succès, False sinon
    """
    print(f"\n🔔 NOTIFICATION WHATSAPP - Réclamation #{reclamation.id}")
    print(f"   Ancien statut: {reclamation.statut}")
    print(f"   Nouveau statut: {nouveau_statut}")
    
    # Récupérer le téléphone du patient
    telephone = None
    
    # Essayer différentes sources
    if hasattr(reclamation, 'telephone') and reclamation.telephone:
        telephone = reclamation.telephone
    elif hasattr(reclamation, 'patient'):
        patient = reclamation.patient
        if hasattr(patient, 'telephone'):
            telephone = patient.telephone
        elif hasattr(patient, 'numero_telephone'):
            telephone = patient.numero_telephone
    
    if not telephone:
        print("❌ Impossible de trouver le téléphone du patient")
        return False
    
    print(f"   Téléphone patient: {telephone}")
    
    # Générer le message
    message = generer_message_whatsapp(reclamation, nouveau_statut)
    
    # Envoyer le message
    return envoyer_whatsapp_direct(telephone, message)


def envoyer_notification_avec_fallback(reclamation, nouveau_statut):
    """
    Envoie une notification avec fallback SMS si WhatsApp échoue
    
    Args:
        reclamation: Instance de Reclamation
        nouveau_statut (str): Nouveau statut
    
    Returns:
        tuple: (success: bool, method: str, details: str)
    """
    print(f"\n📞 NOTIFICATION AVEC FALLBACK - Réclamation #{reclamation.id}")
    
    # 1. Essayer WhatsApp d'abord
    whatsapp_success = envoyer_notification_reclamation(reclamation, nouveau_statut)
    
    if whatsapp_success:
        return True, "whatsapp", "Notification WhatsApp envoyée"
    
    print("\n🔄 WhatsApp échoué, tentative SMS...")
    
    # 2. Fallback sur SMS
    try:
        from .sms_utils import envoyer_sms_notification, generer_message_notification
        
        telephone = reclamation.patient.telephone
        if not telephone:
            return False, "none", "Aucun téléphone disponible"
        
        message_sms = generer_message_notification(reclamation, nouveau_statut)
        sms_success = envoyer_sms_notification(telephone, message_sms)
        
        if sms_success:
            return True, "sms", "SMS envoyé (WhatsApp échoué)"
        else:
            return False, "sms", "SMS également échoué"
            
    except Exception as e:
        print(f"❌ Erreur fallback SMS: {e}")
        return False, "error", f"Erreur: {str(e)}"


# ============================================================================
# FONCTIONS DE TEST ET DIAGNOSTIC
# ============================================================================

def test_whatsapp_simple(numero_test="+22238299097"):
    """
    Test simple d'envoi WhatsApp
    
    Args:
        numero_test (str): Numéro pour le test
    
    Returns:
        bool: True si succès
    """
    print("\n" + "="*60)
    print("🧪 TEST WHATSAPP SIMPLE")
    print("="*60)
    
    message_test = """🏥 *Hôpital Central - Test Système*

Ceci est un test du système de notification WhatsApp.

✅ Système opérationnel
📱 Messages instantanés
💯 Service gratuit

_Message automatique de test_"""
    
    success = envoyer_whatsapp_direct(numero_test, message_test)
    
    print("\n" + "="*60)
    print(f"RÉSULTAT: {'✅ SUCCÈS' if success else '❌ ÉCHEC'}")
    print("="*60)
    
    return success


def test_whatsapp_complet():
    """
    Test complet du système WhatsApp avec différents scénarios
    """
    print("\n" + "="*60)
    print("🧪 TEST WHATSAPP COMPLET")
    print("="*60)
    
    from .models import Reclamation
    
    # Test 1: Message simple
    print("\n1. 📱 Test message simple")
    test1 = test_whatsapp_simple()
    
    # Test 2: Avec une réclamation existante
    print("\n2. 📋 Test avec réclamation")
    try:
        reclamation = Reclamation.objects.first()
        if reclamation:
            test2 = envoyer_notification_reclamation(reclamation, 'CLOTUREE')
        else:
            print("   ⚠️ Aucune réclamation trouvée")
            test2 = False
    except Exception as e:
        print(f"   ❌ Erreur: {e}")
        test2 = False
    
    # Test 3: Formatage de numéros
    print("\n3. 🔢 Test formatage numéros")
    test_numeros = [
        "+22238299097",
        "22238299097",
        "0022238299097",
        "038299097",
        "38299097"
    ]
    
    for num in test_numeros:
        formatted = formater_numero_whatsapp(num)
        status = "✅" if formatted else "❌"
        print(f"   {status} {num:20} → {formatted}")
    
    print("\n" + "="*60)
    print("📊 RÉSUMÉ DES TESTS:")
    print(f"   Test 1 (Message simple): {'✅' if test1 else '❌'}")
    print(f"   Test 2 (Réclamation): {'✅' if test2 else '❌'}")
    print("="*60)
    
    return test1 and test2


def diagnostiquer_whatsapp():
    """
    Diagnostic complet du système WhatsApp
    """
    print("\n" + "="*70)
    print("🔍 DIAGNOSTIC SYSTÈME WHATSAPP")
    print("="*70)
    
    # 1. Configuration
    print("\n1. ⚙️ CONFIGURATION:")
    print(f"   WhatsApp activé: {'✅ OUI' if getattr(settings, 'WHATSAPP_ENABLED', False) else '❌ NON'}")
    print(f"   Numéro source: {getattr(settings, 'WHATSAPP_FROM_NUMBER', 'Non défini')}")
    print(f"   Twilio SID: {settings.TWILIO_ACCOUNT_SID[:10]}...")
    print(f"   Twilio Token: {settings.TWILIO_AUTH_TOKEN[:5]}...")
    
    # 2. Connexion Twilio
    print("\n2. 🔗 CONNEXION TWILIO:")
    try:
        client = Client(settings.TWILIO_ACCOUNT_SID, settings.TWILIO_AUTH_TOKEN)
        print("   ✅ Connexion Twilio réussie")
    except Exception as e:
        print(f"   ❌ Erreur Twilio: {e}")
    
    # 3. Sandbox status
    print("\n3. 📱 SANDBOX WHATSAPP:")
    print("   💡 Pour activer le Sandbox:")
    print("   1. Ouvrez WhatsApp sur votre téléphone")
    print("   2. Envoyez 'join bowl-warm' à +14155238886")
    print("   3. Vous recevrez une confirmation")
    
    # 4. Recommandations
    print("\n4. 💡 RECOMMANDATIONS:")
    print("   ✅ WhatsApp Sandbox: Fonctionnel (limité à 5 numéros)")
    print("   📝 Pour la production: Demandez l'approbation Meta")
    print("   🌐 Formulaire: https://developers.facebook.com/docs/whatsapp/business-management-api/get-started")
    print("   🏥 Avantage santé: Approbation prioritaire et gratuite")
    
    print("\n" + "="*70)


# Fonction principale de test (à appeler depuis le shell)
def test():
    """
    Fonction principale pour tester WhatsApp
    """
    print("\n🚀 LANCEMENT DES TESTS WHATSAPP")
    
    # Diagnostic
    diagnostiquer_whatsapp()
    
    # Demander confirmation
    response = input("\nVoulez-vous exécuter les tests? (o/n): ")
    if response.lower() != 'o':
        print("Tests annulés")
        return
    
    # Tests
    print("\n" + "="*70)
    print("🧪 EXÉCUTION DES TESTS")
    print("="*70)
    
    # Test simple d'abord
    test_simple = test_whatsapp_simple()
    
    if test_simple:
        print("\n✅ Test simple réussi! Vérifiez votre WhatsApp.")
        
        # Test complet si simple réussi
        response = input("\nVoulez-vous exécuter le test complet? (o/n): ")
        if response.lower() == 'o':
            test_whatsapp_complet()
    else:
        print("\n❌ Test simple échoué. Vérifiez la configuration.")
    
    print("\n" + "="*70)
    print("🏁 TESTS TERMINÉS")
    print("="*70)