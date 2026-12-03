from django.conf import settings
from django.db import models


class CargoPainel(models.TextChoices):
    ADMINISTRADOR = 'administrador', 'Administrador'
    OPERADOR = 'operador', 'Operador'


class PerfilPainel(models.Model):
    """Dados extras de usuários Django com acesso ao painel (#/admin)."""

    user = models.OneToOneField(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name='perfil_painel',
        verbose_name='usuário',
    )
    nome_exibicao = models.CharField('nome para exibição', max_length=150, blank=True)
    telefone = models.CharField('telefone', max_length=30, blank=True)
    cargo = models.CharField(
        'perfil de acesso',
        max_length=20,
        choices=CargoPainel.choices,
        default=CargoPainel.OPERADOR,
    )
    observacao = models.TextField('observação', blank=True)
    criado_em = models.DateTimeField('criado em', auto_now_add=True)
    atualizado_em = models.DateTimeField('atualizado em', auto_now=True)

    class Meta:
        verbose_name = 'perfil do painel'
        verbose_name_plural = 'perfis do painel'
        ordering = ['user__username']

    def __str__(self):
        return self.nome_exibicao or self.user.get_username()