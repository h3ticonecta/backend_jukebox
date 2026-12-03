from django.contrib.auth import get_user_model
from django.db.models import Q
from rest_framework import status, viewsets
from rest_framework.decorators import action
from rest_framework.response import Response

from contas.permissions import PodeGerenciarUsuariosPainel
from contas.serializers import UsuarioPainelSerializer, UsuarioPainelWriteSerializer
from contas.services import build_resumo_usuarios, queryset_usuarios_painel

User = get_user_model()


class UsuarioPainelViewSet(viewsets.ModelViewSet):
    """
    Usuários com acesso ao painel administrativo (Django User + PerfilPainel).

    Base: /api/v1/usuarios-painel/
    """

    permission_classes = [PodeGerenciarUsuariosPainel]

    def get_queryset(self):
        qs = queryset_usuarios_painel()
        search = (self.request.query_params.get('search') or '').strip()
        if search:
            qs = qs.filter(
                Q(username__icontains=search)
                | Q(email__icontains=search)
                | Q(first_name__icontains=search)
                | Q(last_name__icontains=search)
                | Q(perfil_painel__nome_exibicao__icontains=search)
            )
        cargo = (self.request.query_params.get('cargo') or '').strip()
        if cargo:
            qs = qs.filter(perfil_painel__cargo=cargo)
        ativo = self.request.query_params.get('ativo')
        if ativo is not None:
            flag = str(ativo).lower() in ('1', 'true', 'sim', 'yes')
            qs = qs.filter(is_active=flag)
        return qs

    def get_serializer_class(self):
        if self.action in ('create', 'update', 'partial_update'):
            return UsuarioPainelWriteSerializer
        return UsuarioPainelSerializer

    def get_serializer_context(self):
        context = super().get_serializer_context()
        if self.action in ('update', 'partial_update'):
            context['user_instance'] = self.get_object()
        elif self.action == 'create':
            context['user_instance'] = None
        return context

    def create(self, request, *args, **kwargs):
        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        user = serializer.save()
        return Response(UsuarioPainelSerializer(user).data, status=status.HTTP_201_CREATED)

    def update(self, request, *args, **kwargs):
        partial = kwargs.pop('partial', False)
        instance = self.get_object()
        serializer = self.get_serializer(
            instance,
            data=request.data,
            partial=partial,
        )
        serializer.is_valid(raise_exception=True)
        user = serializer.save()
        return Response(UsuarioPainelSerializer(user).data)

    def destroy(self, request, *args, **kwargs):
        instance = self.get_object()
        if instance.pk == request.user.pk:
            return Response(
                {
                    'error': {
                        'code': 'CANNOT_DELETE_SELF',
                        'message': 'Você não pode remover o próprio usuário.',
                    },
                },
                status=status.HTTP_400_BAD_REQUEST,
            )
        if instance.is_superuser and not request.user.is_superuser:
            return Response(
                {
                    'error': {
                        'code': 'FORBIDDEN',
                        'message': 'Somente superusuários podem desativar outro superusuário.',
                    },
                },
                status=status.HTTP_403_FORBIDDEN,
            )
        instance.is_active = False
        instance.save(update_fields=['is_active'])
        return Response(status=status.HTTP_204_NO_CONTENT)

    @action(detail=False, methods=['get'], url_path='resumo')
    def resumo(self, request):
        return Response(build_resumo_usuarios(usuario_atual=request.user))