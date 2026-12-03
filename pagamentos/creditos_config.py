from decimal import Decimal

from pagamentos.models import PixCreditoOpcao


def quantidade_creditos_para_valor(valor):
    """Créditos da configuração do admin para o valor em R$; fallback 1 crédito por R$ 1,00."""
    valor_dec = Decimal(valor).quantize(Decimal('0.01'))
    opcao = (
        PixCreditoOpcao.objects.filter(valor_pix=valor_dec, ativo=True).first()
        or PixCreditoOpcao.objects.filter(valor_pix=valor_dec).first()
    )
    if opcao:
        return opcao.quantidade_creditos
    return max(1, int(valor_dec))


# Alias mantido para chamadas existentes.
quantidade_creditos_para_valor_pix = quantidade_creditos_para_valor