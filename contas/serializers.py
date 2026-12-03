from django.contrib.auth import get_user_model
from django.contrib.auth.password_validation import validate_password
from django.db import transaction
from rest_framework import serializers

from contas.models import CargoPainel, PerfilPainel

User = get_user_model()


def _perfil(obj):
    return getattr(obj, 'perfil_painel', None)


class UsuarioPainelSerializer(serializers.ModelSerializer):
    nome_exibicao = serializers.SerializerMethodField()
    telefone = serializers.SerializerMethodField()
    cargo = serializers.SerializerMethodField()
    observacao = serializers.SerializerMethodField()
    criado_em = serializers.SerializerMethodField()
    atualizado_em = serializers.SerializerMethodField()

    class Meta:
        model = User
        fields = [
            'id',
            'username',
            'email',
            'first_name',
            'last_name',
            'nome_exibicao',
            'telefone',
            'cargo',
            'observacao',
            'is_active',
            'is_staff',
            'is_superuser',
            'date_joined',
            'last_login',
            'criado_em',
            'atualizado_em',
        ]
        read_only_fields = fields

    def get_nome_exibicao(self, obj):
        perfil = _perfil(obj)
        return perfil.nome_exibicao if perfil else ''

    def get_telefone(self, obj):
        perfil = _perfil(obj)
        return perfil.telefone if perfil else ''

    def get_cargo(self, obj):
        perfil = _perfil(obj)
        return perfil.cargo if perfil else CargoPainel.OPERADOR

    def get_observacao(self, obj):
        perfil = _perfil(obj)
        return perfil.observacao if perfil else ''

    def get_criado_em(self, obj):
        perfil = _perfil(obj)
        return perfil.criado_em if perfil else None

    def get_atualizado_em(self, obj):
        perfil = _perfil(obj)
        return perfil.atualizado_em if perfil else None


class UsuarioPainelWriteSerializer(serializers.Serializer):
    username = serializers.CharField(max_length=150)
    password = serializers.CharField(write_only=True, required=False, allow_blank=True, min_length=4)
    email = serializers.EmailField(required=False, allow_blank=True, default='')
    first_name = serializers.CharField(required=False, allow_blank=True, default='', max_length=150)
    last_name = serializers.CharField(required=False, allow_blank=True, default='', max_length=150)
    nome_exibicao = serializers.CharField(required=False, allow_blank=True, default='', max_length=150)
    telefone = serializers.CharField(required=False, allow_blank=True, default='', max_length=30)
    cargo = serializers.ChoiceField(choices=CargoPainel.choices, default=CargoPainel.OPERADOR)
    observacao = serializers.CharField(required=False, allow_blank=True, default='')
    is_active = serializers.BooleanField(default=True)

    def validate_username(self, value):
        username = value.strip()
        if not username:
            raise serializers.ValidationError('Informe o nome de usuário.')
        qs = User.objects.filter(username__iexact=username)
        instance = self.context.get('user_instance')
        if instance:
            qs = qs.exclude(pk=instance.pk)
        if qs.exists():
            raise serializers.ValidationError('Já existe um usuário com este login.')
        return username

    def validate(self, attrs):
        creating = self.context.get('user_instance') is None
        password = (attrs.get('password') or '').strip()
        if creating and not password:
            raise serializers.ValidationError({'password': 'Informe a senha do novo usuário.'})
        if password:
            validate_password(password)
            attrs['password'] = password
        else:
            attrs.pop('password', None)
        return attrs

    @transaction.atomic
    def create(self, validated_data):
        password = validated_data.pop('password', '')
        perfil_data = {
            'nome_exibicao': validated_data.pop('nome_exibicao', ''),
            'telefone': validated_data.pop('telefone', ''),
            'cargo': validated_data.pop('cargo', CargoPainel.OPERADOR),
            'observacao': validated_data.pop('observacao', ''),
        }
        user = User(
            username=validated_data['username'],
            email=validated_data.get('email', ''),
            first_name=validated_data.get('first_name', ''),
            last_name=validated_data.get('last_name', ''),
            is_active=validated_data.get('is_active', True),
            is_staff=True,
        )
        user.set_password(password)
        user.save()
        PerfilPainel.objects.create(user=user, **perfil_data)
        return user

    @transaction.atomic
    def update(self, instance, validated_data):
        password = validated_data.pop('password', '') or ''
        perfil_data = {}
        for key in ('nome_exibicao', 'telefone', 'cargo', 'observacao'):
            if key in validated_data:
                perfil_data[key] = validated_data.pop(key)
        for field in ('username', 'email', 'first_name', 'last_name', 'is_active'):
            if field in validated_data:
                setattr(instance, field, validated_data[field])
        instance.is_staff = True
        if password:
            instance.set_password(password)
        instance.save()

        perfil, _ = PerfilPainel.objects.get_or_create(
            user=instance,
            defaults={'cargo': CargoPainel.OPERADOR},
        )
        for key, value in perfil_data.items():
            setattr(perfil, key, value)
        perfil.save()
        return instance

    def to_representation(self, instance):
        return UsuarioPainelSerializer(instance).data