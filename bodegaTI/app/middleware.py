import re
from django.shortcuts import redirect
from django.conf import settings

class LoginRequiredMiddleware:
    def __init__(self, get_response):
        self.get_response = get_response
        self.exempt_urls = [
            re.compile(r'^/$'),
            re.compile(r'^/registrarse/?$'),
            re.compile(r'^/recuperar_contraseña/?$'),
            re.compile(r'^/recuperar/?$'),
            re.compile(r'^/admin/'),
        ]

        if settings.MEDIA_URL:
            self.exempt_urls.append(re.compile(r'^' + re.escape(settings.MEDIA_URL)))
        if settings.STATIC_URL:
            self.exempt_urls.append(re.compile(r'^' + re.escape(settings.STATIC_URL)))

    def __call__(self, request):
        path = request.path_info

        if any(pattern.match(path) for pattern in self.exempt_urls):
            return self.get_response(request)

        if not request.session.get('usuario_id'):
            return redirect('login')

        return self.get_response(request)
