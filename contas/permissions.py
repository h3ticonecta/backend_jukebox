from rest_framework.permissions import BasePermission

from contas.models import CargoPainel


def usuario_pode_gerenciar_painel(user) -> bool:
    if not user or not user.is_authenticated or not user.is_staff:
        return False
    if user.is_superuser:
        return True
    perfil = getattr(user, 'perfil_painel', None)
    return bool(perfil and perfil.cargo == CargoPainel.ADMINISTRADOR)


class PodeGerenciarUsuariosPainel(BasePermission):
    """Staff com perfil administrador (ou superuser) pode alterar usuários do painel."""

    message = 'Apenas administradores do painel podem gerenciar usuários.'

    def has_permission(self, request, view):
        if not request.user or not request.user.is_authenticated:
            return False
        if view.action in ('list', 'retrieve', 'resumo'):
            return request.user.is_staff
        return usuario_pode_gerenciar_painel(request.user)

    def has_object_permission(self, request, view, obj):
        if view.action in ('list', 'retrieve', 'resumo'):
            return request.user.is_staff
        if view.action == 'destroy' and obj.pk == request.user.pk:
            return False
        return usuario_pode_gerenciar_painel(request.user)