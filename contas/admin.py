from django.contrib import admin

from contas.models import PerfilPainel


@admin.register(PerfilPainel)
class PerfilPainelAdmin(admin.ModelAdmin):
    list_display = ('user', 'nome_exibicao', 'cargo', 'telefone', 'criado_em')
    list_filter = ('cargo',)
    search_fields = ('user__username', 'nome_exibicao', 'telefone')
    raw_id_fields = ('user',)