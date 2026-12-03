import re
from decimal import Decimal

from django.db import migrations, models


def _lookup_creditos(PixCreditoOpcao, valor):
    valor_dec = Decimal(str(valor)).quantize(Decimal('0.01'))
    opcao = PixCreditoOpcao.objects.filter(valor_pix=valor_dec, ativo=True).first()
    if opcao:
        return opcao.quantidade_creditos
    return max(1, int(valor_dec))


def preencher_quantidade_creditos(apps, schema_editor):
    Credito = apps.get_model('maquinas', 'Credito')
    PixCreditoOpcao = apps.get_model('pagamentos', 'PixCreditoOpcao')
    pix_valor_re = re.compile(r'PIX R\$ ([0-9]+(?:[.,][0-9]{1,2})?)', re.IGNORECASE)

    for credito in Credito.objects.all().iterator():
        if credito.origem == 'pix':
            credito.quantidade_creditos = max(1, int(Decimal(str(credito.valor))))
            match = pix_valor_re.search(credito.observacao or '')
            if match:
                raw = match.group(1).replace(',', '.')
                credito.valor = Decimal(raw).quantize(Decimal('0.01'))
        else:
            credito.quantidade_creditos = _lookup_creditos(PixCreditoOpcao, credito.valor)
        credito.save(update_fields=['quantidade_creditos', 'valor'])


class Migration(migrations.Migration):

    dependencies = [
        ('maquinas', '0006_roleta_config'),
        ('pagamentos', '0003_pix_credito_config'),
    ]

    operations = [
        migrations.AddField(
            model_name='credito',
            name='quantidade_creditos',
            field=models.PositiveIntegerField(
                default=1,
                help_text='Créditos concedidos na máquina (configuração em Pagamentos → créditos).',
                verbose_name='quantidade de créditos',
            ),
            preserve_default=False,
        ),
        migrations.RunPython(preencher_quantidade_creditos, migrations.RunPython.noop),
    ]