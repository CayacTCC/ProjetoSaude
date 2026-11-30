"""
URL configuration for BaHospital project.

The `urlpatterns` list routes URLs to views. For more information please see:
    https://docs.djangoproject.com/en/6.0/topics/http/urls/
Examples:
Function views
    1. Add an import:  from my_app import views
    2. Add a URL to urlpatterns:  path('', views.home, name='home')
Class-based views
    1. Add an import:  from other_app.views import Home
    2. Add a URL to urlpatterns:  path('', Home.as_view(), name='home')
Including another URLconf
    1. Import the include() function: from django.urls import include, path
    2. Add a URL to urlpatterns:  path('blog/', include('blog.urls'))
"""
from django.contrib import admin
from django.urls import path, include
from pacientes import views
from agendamentos import views as agendamento_views

urlpatterns = [
    path('admin/', admin.site.urls),
    path('', views.menu_vitrine, name='home_publica'),
    path('painel/', views.menu_painel, name='home_privada'),
    path('login/', views.login_view, name='pagina_login'),
    path('cadastro/', views.cadastro_view, name='pagina_cadastro'),
    path('perfil/', views.perfil_view, name='perfil_usuario'),
    path('agendamentos/', include('agendamentos.urls')),
    path('buscar/', include('buscar.urls')),
    path('hospitais/', include('hospital.urls')),
    path('consultas/', agendamento_views.minhas_consultas, name='minhas_consultas'),
    path('sair/', views.logout_view, name='logout'),
]