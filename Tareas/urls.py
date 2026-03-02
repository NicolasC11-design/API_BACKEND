from django.urls import path
from .views import TareaAPIView
from .views_auth import RegistroAPIView, LoginAPIView
from .views_perfil import PerfilImagenApiView

urlpatterns = [
    path('auth/registro/', RegistroAPIView.as_view(), name='Registro'),
    path('auth/login/', LoginAPIView.as_view(), name='Login'),


    path('tareas/', TareaAPIView.as_view(), name='Tareas'),
    path('tareas/<str:id>/', TareaAPIView.as_view(), name='Actualizar'),
    path('tareas/<str:id>/', TareaAPIView.as_view(), name='Eliminar'),

    path('perfil/foto/', PerfilImagenApiView.as_view(), name='api_perfil_foto')
    
]   