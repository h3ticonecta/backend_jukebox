from django.contrib.auth import get_user_model

User = get_user_model()


def queryset_usuarios_painel():
    return (
        User.objects.filter(is_staff=True)
        .select_related('perfil_painel')
        .order_by('username')
    )


def build_resumo_usuarios(*, usuario_atual):
    qs = queryset_usuarios_painel()
    return {
        'total_usuarios': qs.count(),
        'usuarios_ativos': qs.filter(is_active=True).count(),
        'usuarios_inativos': qs.filter(is_active=False).count(),
        'usuario_atual_id': usuario_atual.pk if usuario_atual.is_authenticated else None,
        'pode_gerenciar': usuario_pode_gerenciar_from_user(usuario_atual),
    }


def usuario_pode_gerenciar_from_user(user) -> bool:
    from contas.permissions import usuario_pode_gerenciar_painel

    return usuario_pode_gerenciar_painel(user)