class CustomCorsMiddleware:
    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        response = self.get_response(request)
        
        # Récupère l'origine de la requête
        origin = request.META.get('HTTP_ORIGIN', '')
        
        # Autorise les origines localhost
        if 'localhost' in origin or '127.0.0.1' in origin:
            response['Access-Control-Allow-Origin'] = origin
            response['Access-Control-Allow-Credentials'] = 'true'
            response['Access-Control-Allow-Methods'] = 'GET, POST, PUT, DELETE, OPTIONS'
            response['Access-Control-Allow-Headers'] = 'accept, accept-encoding, authorization, content-type, dnt, origin, user-agent, x-csrftoken, x-requested-with, cookie'
            response['Access-Control-Expose-Headers'] = 'set-cookie'
        
        return response