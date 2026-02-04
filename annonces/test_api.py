# annonces/test_api.py
from django.http import JsonResponse
from django.views.decorators.csrf import csrf_exempt
import json
from datetime import datetime

@csrf_exempt
def test_api(request):
    """Test API endpoint"""
    return JsonResponse({
        'success': True,
        'message': 'API Django fonctionne!',
        'timestamp': datetime.now().isoformat(),
        'method': request.method,
        'path': request.path
    })

@csrf_exempt
def test_departements(request):
    """Test départements endpoint"""
    departements = [
        {'id': 1, 'nom_departement': 'Cardiologie'},
        {'id': 2, 'nom_departement': 'Urgences'},
        {'id': 3, 'nom_departement': 'Pédiatrie'},
        {'id': 4, 'nom_departement': 'Radiologie'},
    ]
    return JsonResponse({
        'success': True,
        'departements': departements,
        'count': len(departements)
    })

@csrf_exempt
def test_verify_patient(request):
    """Test vérification patient"""
    if request.method == 'POST':
        try:
            data = json.loads(request.body)
            return JsonResponse({
                'success': True,
                'patient': {
                    'id': 123,
                    'nom': data.get('nom', 'Test'),
                    'prenom': data.get('prenom', 'Patient'),
                    'telephone': data.get('telephone', '+22212345678'),
                    'email': 'test@example.com'
                }
            })
        except Exception as e:
            return JsonResponse({'success': False, 'error': str(e)})
    return JsonResponse({'success': False, 'message': 'POST required'})

@csrf_exempt
def test_create_reclamation(request):
    """Test création réclamation"""
    if request.method == 'POST':
        try:
            data = json.loads(request.body)
            return JsonResponse({
                'success': True,
                'message': 'Réclamation créée',
                'reclamation_id': 456
            })
        except Exception as e:
            return JsonResponse({'success': False, 'error': str(e)})
    return JsonResponse({'success': False, 'message': 'POST required'})