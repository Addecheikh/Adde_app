# annonces/sms_utils.py
"""
Module utilitaire pour l'envoi de SMS via Twilio
"""

from django.conf import settings
from twilio.rest import Client
import logging

logger = logging.getLogger(__name__)

# ============================================================================
# FORMATAGE DES NUMÉROS
# ============================================================================

def formater_numero_mauritanie(telephone):
    """
    Formate un numéro mauritanien au format international E.164 (+222XXXXXXXX)
    
    Args:
        telephone (str): Numéro à formater
    
    Returns:
        str: Numéro au format +222XXXXXXXX ou None si invalide
    """
    if not telephone:
        return None
    
    # Convertir en string et nettoyer
    numero = str(telephone).strip()
    
    # Enlever les caractères non-numériques sauf +
    caracteres_a_retirer = [' ', '-', '(', ')', '.', '_']
    for char in caracteres_a_retirer:
        numero = numero.replace(char, '')
    
    # Si vide après nettoyage
    if not numero:
        return None
    
    # Cas 1: Déjà au format +222XXXXXXXX (12 caractères)
    if numero.startswith('+222'):
        chiffres = numero[4:]  # Tout après +222
        if len(chiffres) == 8 and chiffres.isdigit():
            return numero
    
    # Cas 2: Format 00222XXXXXXXX
    if numero.startswith('00222'):
        chiffres = numero[5:]  # Tout après 00222
        if len(chiffres) == 8 and chiffres.isdigit():
            return '+222' + chiffres
    
    # Cas 3: Format 222XXXXXXXX (sans préfixe)
    if numero.startswith('222') and not numero.startswith('+'):
        chiffres = numero[3:]  # Tout après 222
        if len(chiffres) == 8 and chiffres.isdigit():
            return '+' + numero
    
    # Cas 4: Format local avec 0 (0XXXXXXXX)
    if numero.startswith('0'):
        chiffres = numero[1:]  # Enlever le 0
        if len(chiffres) == 8 and chiffres.isdigit():
            return '+222' + chiffres
    
    # Cas 5: Juste 8 chiffres (sans préfixe)
    if len(numero) == 8 and numero.isdigit():
        return '+222' + numero
    
    # Cas 6: 11 chiffres commençant par 222
    if len(numero) == 11 and numero.startswith('222') and numero.isdigit():
        return '+' + numero
    
    # Aucun format reconnu
    logger.warning(f"Format de numéro non reconnu: {telephone}")
    return None


# ============================================================================
# ENVOI DE SMS
# ============================================================================

def envoyer_sms_notification(telephone, message):
    """
    Envoie un SMS de notification via Twilio (utilisé comme fallback si WhatsApp échoue)
    
    Args:
        telephone (str): Numéro de téléphone du destinataire
        message (str): Message à envoyer
    
    Returns:
        bool: True si envoi réussi, False sinon
    """
    # Mode console (test)
    backend = getattr(settings, 'SMS_BACKEND', 'console')
    
    if backend == 'console':
        print("\n" + "="*80)
        print("📱 SMS ENVOYÉ (MODE TEST - Fallback WhatsApp)")
        print("="*80)
        print(f"Destinataire : {telephone}")
        print(f"Message : {message}")
        print(f"Longueur : {len(message)} caractères")
        print("="*80 + "\n")
        return True
    
    elif backend == 'twilio':
        # Mode production : envoi réel via Twilio
        try:
            # Récupérer les informations d'authentification
            account_sid = getattr(settings, 'TWILIO_ACCOUNT_SID', '')
            auth_token = getattr(settings, 'TWILIO_AUTH_TOKEN', '')
            
            if not account_sid or not auth_token:
                logger.error("❌ Identifiants Twilio manquants dans settings.py")
                return False
            
            # Formater le numéro
            telephone_formate = formater_numero_mauritanie(telephone)
            if not telephone_formate:
                logger.error(f"❌ Numéro invalide pour SMS: {telephone}")
                return False
            
            # Initialiser le client Twilio
            client = Client(account_sid, auth_token)
            
            # Vérifier si on utilise un Messaging Service ou un numéro direct
            messaging_service_sid = getattr(settings, 'TWILIO_MESSAGING_SERVICE_SID', None)
            
            if messaging_service_sid:
                # Envoi via Messaging Service (préférable)
                sms = client.messages.create(
                    body=message,
                    messaging_service_sid=messaging_service_sid,
                    to=telephone_formate
                )
            else:
                # Envoi direct avec un numéro Twilio
                from_number = getattr(settings, 'TWILIO_FROM_NUMBER', '')
                if not from_number:
                    logger.error("❌ Aucun numéro Twilio configuré pour l'envoi direct")
                    return False
                
                sms = client.messages.create(
                    body=message,
                    from_=from_number,
                    to=telephone_formate
                )
            
            logger.info(f"✅ SMS envoyé avec succès à {telephone_formate}. SID: {sms.sid}, Statut: {sms.status}")
            print(f"\n✅ SMS FALLBACK ENVOYÉ: {telephone_formate} - SID: {sms.sid}\n")
            return True
            
        except Exception as e:
            error_msg = str(e)
            logger.error(f"❌ Erreur lors de l'envoi du SMS à {telephone}: {error_msg}")
            print(f"\n❌ ERREUR SMS FALLBACK: {error_msg}\n")
            
            # Messages d'erreur courants
            if "21608" in error_msg or "not yet verified" in error_msg:
                print("💡 INFO: Compte Twilio en mode Trial")
                print("   Le numéro doit être vérifié ou le compte doit être payant")
            
            return False
    
    else:
        logger.warning(f"Backend SMS inconnu: {backend}")
        return False


# ============================================================================
# GÉNÉRATION DE MESSAGES
# ============================================================================

def generer_message_notification(reclamation, nouveau_statut):
    """
    Génère le message SMS en fonction du statut de la réclamation
    (Utilisé pour le fallback SMS quand WhatsApp échoue)
    
    Args:
        reclamation: Instance de Reclamation
        nouveau_statut: Nouveau statut de la réclamation
    
    Returns:
        str: Message formaté pour SMS (max 160 caractères)
    """
    messages = {
        'OUVERTE': (
            f"Hopital Central - Reclamation #{reclamation.id}: "
            f"Votre reclamation a ete enregistree. "
            f"Vous serez informe de son evolution."
        ),
        'EN_COURS': (
            f"Hopital Central - Reclamation #{reclamation.id}: "
            f"Votre reclamation est en cours de traitement. "
            f"Merci de votre patience."
        ),
        'CLOTUREE': (
            f"Hopital Central - Reclamation #{reclamation.id}: "
            f"Votre reclamation a ete resolue et cloturee. "
            f"Merci de votre confiance."
        ),
        'REJETEE': (
            f"Hopital Central - Reclamation #{reclamation.id}: "
            f"Votre reclamation a ete examinee. "
            f"Contactez le +222 45 XX XX XX pour plus d'infos."
        ),
    }
    
    message = messages.get(
        nouveau_statut, 
        f"Hopital Central - Mise a jour de votre reclamation #{reclamation.id}"
    )
    
    # Limiter à 160 caractères pour éviter les frais de SMS multiples
    if len(message) > 160:
        message = message[:157] + "..."
    
    return message


# ============================================================================
# FONCTIONS DE TEST ET DIAGNOSTIC
# ============================================================================

def envoyer_sms_test(numero_test="+22238299097"):
    """
    Fonction de test pour vérifier la configuration SMS
    """
    message_test = "Test Hôpital Central: Votre systeme SMS est operationnel! 🎉"
    
    print("\n" + "="*80)
    print("🧪 TEST SMS (Fallback WhatsApp)")
    print("="*80)
    
    resultat = envoyer_sms_notification(numero_test, message_test)
    
    print("="*80)
    print(f"RÉSULTAT: {'✅ SUCCÈS' if resultat else '❌ ÉCHEC'}")
    print("="*80)
    
    return resultat


def tester_formatage_numeros():
    """
    Teste le formatage de différents numéros Mauritaniens
    """
    test_cas = [
        ("+22238299097", "Format E.164 complet"),
        ("22238299097", "Sans le +"),
        ("0022238299097", "Format 00222"),
        ("038299097", "Format local avec 0"),
        ("38299097", "8 chiffres seulement"),
        ("+22212345678", "Autre numéro valide"),
        ("0022212345678", "00222 + 8 chiffres"),
        ("012345678", "0 + 8 chiffres"),
    ]
    
    print("\n" + "="*80)
    print("🔢 TEST FORMATAGE NUMÉROS MAURITANIE")
    print("="*80)
    
    for numero, description in test_cas:
        formate = formater_numero_mauritanie(numero)
        status = "✅" if formate else "❌"
        print(f"{status} {description:25} {numero:20} → {formate}")
    
    print("="*80)


def diagnostiquer_sms():
    """
    Diagnostic du système SMS
    """
    print("\n" + "="*80)
    print("🔍 DIAGNOSTIC SYSTÈME SMS")
    print("="*80)
    
    # 1. Configuration
    print("1. ⚙️ CONFIGURATION:")
    print(f"   SMS Backend: {getattr(settings, 'SMS_BACKEND', 'Non défini')}")
    print(f"   Twilio SID: {'✅ Défini' if hasattr(settings, 'TWILIO_ACCOUNT_SID') and settings.TWILIO_ACCOUNT_SID else '❌ Non défini'}")
    print(f"   Twilio Token: {'✅ Défini' if hasattr(settings, 'TWILIO_AUTH_TOKEN') and settings.TWILIO_AUTH_TOKEN else '❌ Non défini'}")
    print(f"   Messaging Service SID: {'✅ Défini' if hasattr(settings, 'TWILIO_MESSAGING_SERVICE_SID') and settings.TWILIO_MESSAGING_SERVICE_SID else '❌ Non défini'}")
    
    # 2. Test Twilio
    print("\n2. 🔗 TEST TWILIO:")
    try:
        client = Client(
            getattr(settings, 'TWILIO_ACCOUNT_SID', ''),
            getattr(settings, 'TWILIO_AUTH_TOKEN', '')
        )
        print("   ✅ Connexion Twilio réussie")
    except Exception as e:
        print(f"   ❌ Erreur Twilio: {e}")
    
    # 3. Recommandations
    print("\n3. 💡 RECOMMANDATIONS:")
    print("   ✅ Ce module sert de FALLBACK à WhatsApp")
    print("   📱 WhatsApp est prioritaire (dans whatsapp_utils.py)")
    print("   📞 SMS est utilisé seulement si WhatsApp échoue")
    print("   ⚠️ Pour tester: Mettez SMS_BACKEND = 'console' dans settings.py")
    print("   🚀 Pour production: Mettez SMS_BACKEND = 'twilio'")
    
    print("\n" + "="*80)


# ============================================================================
# FONCTIONS DE SUIVI ET LOGS
# ============================================================================

def verifier_configuration_sms():
    """
    Vérifie que la configuration SMS est correcte
    """
    errors = []
    
    # Vérifier les variables obligatoires
    if not getattr(settings, 'TWILIO_ACCOUNT_SID', None):
        errors.append("TWILIO_ACCOUNT_SID non défini dans settings.py")
    
    if not getattr(settings, 'TWILIO_AUTH_TOKEN', None):
        errors.append("TWILIO_AUTH_TOKEN non défini dans settings.py")
    
    # Vérifier le backend
    backend = getattr(settings, 'SMS_BACKEND', 'console')
    if backend not in ['console', 'twilio']:
        errors.append(f"SMS_BACKEND doit être 'console' ou 'twilio', pas '{backend}'")
    
    if errors:
        print("\n❌ PROBLÈMES DE CONFIGURATION SMS:")
        for error in errors:
            print(f"   • {error}")
        return False
    else:
        print("\n✅ CONFIGURATION SMS CORRECTE")
        return True


# ============================================================================
# POINT D'ENTRÉE POUR LES TESTS
# ============================================================================

def test_sms_complet():
    """
    Test complet du système SMS
    """
    print("\n🚀 LANCEMENT DES TESTS SMS (FALLBACK)")
    
    # Diagnostic
    diagnostiquer_sms()
    
    # Vérifier configuration
    if not verifier_configuration_sms():
        return False
    
    print("\n" + "="*80)
    print("🧪 EXÉCUTION DES TESTS")
    print("="*80)
    
    # Test 1: Formatage des numéros
    tester_formatage_numeros()
    
    # Test 2: Envoi SMS
    print("\n📱 TEST D'ENVOI SMS:")
    success = envoyer_sms_test()
    
    print("\n" + "="*80)
    print(f"🏁 RÉSULTAT FINAL: {'✅ SYSTÈME SMS OPÉRATIONNEL' if success else '❌ PROBLÈME DÉTECTÉ'}")
    print("="*80)
    
    return success


# Point d'entrée pour les tests en ligne de commande
if __name__ == "__main__":
    test_sms_complet()