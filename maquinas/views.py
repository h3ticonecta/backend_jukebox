from django.utils import timezone
from rest_framework import status, viewsets
from rest_framework.decorators import action
from rest_framework.exceptions import AuthenticationFailed
from rest_framework.permissions import AllowAny, IsAuthenticated
from rest_framework.response import Response

from maquinas.auth import resolve_maquina
from maquinas.models import Credito, Maquina, MusicaTocada
from pagamentos.creditos_config import quantidade_creditos_para_valor
from maquinas.serializers import (
    CreditoCreateSerializer,
    CreditoSerializer,
    MaquinaAuthSerializer,
    MaquinaSerializer,
    MaquinaWriteSerializer,
    MusicaTocadaCreateSerializer,
    MusicaTocadaSerializer,
)
from maquinas.services import (
    leitura_faturamento,
    painel_administrativo,
    relatorio_faturamento,
    relatorio_mais_tocadas,
)
from maquinas.roleta_serializers import RoletaConfigWriteSerializer
from maquinas.roleta_services import (
    get_or_create_roleta_config,
    roleta_config_payload,
    update_roleta_config,
)
from maquinas.teclas import payload_teclas_config


class MaquinaViewSet(viewsets.ModelViewSet):
    queryset = Maquina.objects.all()
    permission_classes = [IsAuthenticated]

    def get_serializer_class(self):
        if self.action in ('create', 'update', 'partial_update'):
            return MaquinaWriteSerializer
        return MaquinaSerializer

    def create(self, request, *args, **kwargs):
        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        self.perform_create(serializer)
        return Response(
            MaquinaSerializer(serializer.instance).data,
            status=status.HTTP_201_CREATED,
        )

    def update(self, request, *args, **kwargs):
        partial = kwargs.pop('partial', False)
        instance = self.get_object()
        serializer = self.get_serializer(instance, data=request.data, partial=partial)
        serializer.is_valid(raise_exception=True)
        self.perform_update(serializer)
        return Response(MaquinaSerializer(serializer.instance).data)

    @action(detail=False, methods=['post'], url_path='auth', permission_classes=[AllowAny])
    def auth(self, request):
        """POST /api/v1/maquinas/auth/ — vincula a jukebox pelo usuário e senha."""
        serializer = MaquinaAuthSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        usuario = serializer.validated_data['usuario'].strip()
        senha = serializer.validated_data['senha']
        maquina = Maquina.objects.filter(usuario__iexact=usuario).first()

        if maquina is None or not maquina.check_password(senha):
            return Response(
                {'error': {'code': 'INVALID_CREDENTIALS', 'message': 'Usuário ou senha inválidos.'}},
                status=status.HTTP_400_BAD_REQUEST,
            )

        if not maquina.is_active:
            return Response(
                {'error': {'code': 'MACHINE_INACTIVE', 'message': 'Esta máquina está inativa.'}},
                status=status.HTTP_403_FORBIDDEN,
            )

        maquina.last_login_at = timezone.now()
        maquina.save(update_fields=['last_login_at', 'updated_at'])

        return Response({
            'id': maquina.id,
            'nome_jukebox': maquina.nome_jukebox,
            'usuario': maquina.usuario,
            'token': maquina.api_token,
            'teclas': maquina.get_teclas(),
            'updated_at': maquina.updated_at,
            **payload_teclas_config(),
        })

    @action(detail=False, methods=['get'], url_path='config', permission_classes=[AllowAny])
    def config(self, request):
        """GET /api/v1/maquinas/config/ — teclas e dados da máquina autenticada."""
        try:
            maquina = resolve_maquina(request)
        except AuthenticationFailed as exc:
            return Response(
                {'error': {'code': 'UNAUTHORIZED', 'message': str(exc)}},
                status=status.HTTP_401_UNAUTHORIZED,
            )

        return Response({
            'id': maquina.id,
            'nome_jukebox': maquina.nome_jukebox,
            'usuario': maquina.usuario,
            'teclas': maquina.get_teclas(),
            'updated_at': maquina.updated_at,
            **payload_teclas_config(),
        })

    @action(detail=False, methods=['post'], url_path='creditos', permission_classes=[AllowAny])
    def creditos(self, request):
        """POST /api/v1/maquinas/creditos/ — registra dinheiro inserido na máquina."""
        serializer = CreditoCreateSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        try:
            maquina = resolve_maquina(request)
        except AuthenticationFailed as exc:
            return Response(
                {'error': {'code': 'UNAUTHORIZED', 'message': str(exc)}},
                status=status.HTTP_401_UNAUTHORIZED,
            )

        valor_reais = serializer.validated_data['valor']
        qtd_creditos = quantidade_creditos_para_valor(valor_reais)
        credito = Credito.objects.create(
            maquina=maquina,
            valor=valor_reais,
            quantidade_creditos=qtd_creditos,
            origem=serializer.validated_data.get('origem') or 'moeda',
            observacao=serializer.validated_data.get('observacao') or '',
        )
        return Response(CreditoSerializer(credito).data, status=status.HTTP_201_CREATED)

    @action(detail=False, methods=['post'], url_path='tocadas', permission_classes=[AllowAny])
    def tocadas(self, request):
        """POST /api/v1/maquinas/tocadas/ — registra a música escolhida para tocar."""
        serializer = MusicaTocadaCreateSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        try:
            maquina = resolve_maquina(request)
        except AuthenticationFailed as exc:
            return Response(
                {'error': {'code': 'UNAUTHORIZED', 'message': str(exc)}},
                status=status.HTTP_401_UNAUTHORIZED,
            )

        data = serializer.validated_data
        nome = data.get('musica_nome') or data['musica_key'].rstrip('/').split('/')[-1]
        tocada = MusicaTocada.objects.create(
            maquina=maquina,
            musica_key=data['musica_key'],
            musica_nome=nome,
            titulo=data.get('titulo') or nome,
            pasta=data.get('pasta') or '',
            media_type=data.get('media_type') or 'audio',
            media_url=data.get('media_url') or '',
            cover_url=data.get('cover_url') or '',
            valor=data.get('valor'),
        )
        return Response(MusicaTocadaSerializer(tocada).data, status=status.HTTP_201_CREATED)

    @action(detail=False, methods=['get'], url_path='leitura', permission_classes=[AllowAny])
    def leitura(self, request):
        """GET /api/v1/maquinas/leitura/ — faturamento da máquina autenticada."""
        try:
            maquina = resolve_maquina(request)
        except AuthenticationFailed as exc:
            return Response(
                {'error': {'code': 'UNAUTHORIZED', 'message': str(exc)}},
                status=status.HTTP_401_UNAUTHORIZED,
            )

        data_inicio = (
            request.query_params.get('data_inicio')
            or request.query_params.get('inicio')
            or None
        )
        data_fim = (
            request.query_params.get('data_fim')
            or request.query_params.get('fim')
            or None
        )

        return Response(leitura_faturamento(
            maquina,
            data_inicio=data_inicio,
            data_fim=data_fim,
        ))

    @action(detail=True, methods=['get', 'put', 'patch'], url_path='roleta')
    def roleta_maquina(self, request, pk=None):
        """GET/PUT/PATCH /api/v1/maquinas/{id}/roleta/ — configuração da roleta (admin)."""
        maquina = self.get_object()
        config = get_or_create_roleta_config(maquina)
        if request.method == 'GET':
            return Response(roleta_config_payload(config))

        partial = request.method == 'PATCH'
        serializer = RoletaConfigWriteSerializer(data=request.data, partial=partial)
        serializer.is_valid(raise_exception=True)
        try:
            update_roleta_config(maquina, serializer.validated_data)
        except ValueError as exc:
            return Response(
                {'error': {'code': 'VALIDATION_ERROR', 'message': str(exc)}},
                status=status.HTTP_400_BAD_REQUEST,
            )
        config = get_or_create_roleta_config(maquina)
        return Response(roleta_config_payload(config))

    @action(detail=False, methods=['get'], url_path='roleta', permission_classes=[AllowAny])
    def roleta_jukebox(self, request):
        """GET /api/v1/maquinas/roleta/ — roleta da máquina autenticada."""
        try:
            maquina = resolve_maquina(request)
        except AuthenticationFailed as exc:
            return Response(
                {'error': {'code': 'UNAUTHORIZED', 'message': str(exc)}},
                status=status.HTTP_401_UNAUTHORIZED,
            )
        config = get_or_create_roleta_config(maquina)
        if not config.ativada:
            return Response({
                'ativada': False,
                'maquina_id': maquina.id,
                'nome_jukebox': maquina.nome_jukebox,
            })
        return Response(roleta_config_payload(config))

    @action(detail=False, methods=['get'], url_path='painel-administrativo')
    def painel_administrativo_view(self, request):
        """GET /api/v1/maquinas/painel-administrativo/ — dashboard do painel admin (SPA #/admin)."""
        return Response(painel_administrativo(
            maquina_id=request.query_params.get('maquina_id'),
            inicio=(
                request.query_params.get('inicio')
                or request.query_params.get('data_inicio')
            ),
            fim=(
                request.query_params.get('fim')
                or request.query_params.get('data_fim')
            ),
            periodo=request.query_params.get('periodo') or request.query_params.get('preset'),
            status=request.query_params.get('status'),
        ))

    @action(detail=False, methods=['get'], url_path='relatorio-faturamento')
    def relatorio_faturamento_view(self, request):
        """GET /api/v1/maquinas/relatorio-faturamento/"""
        return Response(relatorio_faturamento(
            maquina_id=request.query_params.get('maquina_id'),
            inicio=request.query_params.get('inicio'),
            fim=request.query_params.get('fim'),
        ))

    @action(detail=False, methods=['get'], url_path='relatorio-mais-tocadas')
    def relatorio_mais_tocadas_view(self, request):
        """GET /api/v1/maquinas/relatorio-mais-tocadas/"""
        return Response(relatorio_mais_tocadas(
            maquina_id=request.query_params.get('maquina_id'),
            inicio=request.query_params.get('inicio'),
            fim=request.query_params.get('fim'),
            limit=request.query_params.get('limit') or 20,
        ))
