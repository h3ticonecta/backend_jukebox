from django.db import migrations


def criar_perfis_staff(apps, schema_editor):
    User = apps.get_model('auth', 'User')
    PerfilPainel = apps.get_model('contas', 'PerfilPainel')
    for user in User.objects.filter(is_staff=True).iterator():
        if PerfilPainel.objects.filter(user_id=user.pk).exists():
            continue
        cargo = 'administrador' if user.is_superuser else 'operador'
        nome = f'{user.first_name} {user.last_name}'.strip() or user.username
        PerfilPainel.objects.create(
            user_id=user.pk,
            nome_exibicao=nome,
            cargo=cargo,
        )


class Migration(migrations.Migration):

    dependencies = [
        ('contas', '0001_initial'),
    ]

    operations = [
        migrations.RunPython(criar_perfis_staff, migrations.RunPython.noop),
    ]