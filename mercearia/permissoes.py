from functools import wraps

from django.contrib.auth.decorators import login_required
from django.core.exceptions import PermissionDenied

GRUPO_DONO = "Dono"


def eh_dono(user):
    return user.is_authenticated and (
        user.is_superuser or user.groups.filter(name=GRUPO_DONO).exists()
    )


def dono_required(view):
    """Visitante vai para o login; usuário logado que não é dono recebe 403."""

    @wraps(view)
    @login_required
    def _view(request, *args, **kwargs):
        if not eh_dono(request.user):
            raise PermissionDenied
        return view(request, *args, **kwargs)

    return _view

def contexto_permissoes(request):
    return {"eh_dono": eh_dono(request.user)}