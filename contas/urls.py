from django.urls import include, path
from rest_framework.routers import DefaultRouter

from contas.views import UsuarioPainelViewSet

router = DefaultRouter()
router.register('usuarios-painel', UsuarioPainelViewSet, basename='usuarios-painel')

urlpatterns = [
    path('', include(router.urls)),
]