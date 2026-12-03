import django.db.models.deletion
from django.conf import settings
from django.db import migrations, models


class Migration(migrations.Migration):

    initial = True

    dependencies = [
        migrations.swappable_dependency(settings.AUTH_USER_MODEL),
    ]

    operations = [
        migrations.CreateModel(
            name='PerfilPainel',
            fields=[
                ('id', models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name='ID')),
                ('nome_exibicao', models.CharField(blank=True, max_length=150, verbose_name='nome para exibição')),
                ('telefone', models.CharField(blank=True, max_length=30, verbose_name='telefone')),
                (
                    'cargo',
                    models.CharField(
                        choices=[('administrador', 'Administrador'), ('operador', 'Operador')],
                        default='operador',
                        max_length=20,
                        verbose_name='perfil de acesso',
                    ),
                ),
                ('observacao', models.TextField(blank=True, verbose_name='observação')),
                ('criado_em', models.DateTimeField(auto_now_add=True, verbose_name='criado em')),
                ('atualizado_em', models.DateTimeField(auto_now=True, verbose_name='atualizado em')),
                (
                    'user',
                    models.OneToOneField(
                        on_delete=django.db.models.deletion.CASCADE,
                        related_name='perfil_painel',
                        to=settings.AUTH_USER_MODEL,
                        verbose_name='usuário',
                    ),
                ),
            ],
            options={
                'verbose_name': 'perfil do painel',
                'verbose_name_plural': 'perfis do painel',
                'ordering': ['user__username'],
            },
        ),
    ]