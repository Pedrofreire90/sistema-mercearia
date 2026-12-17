from django.contrib import admin
from django.contrib.auth import views as auth_views
from django.urls import include, path
from django.views.generic import RedirectView
from vendas import views as vendas_views

urlpatterns = [
    path("", RedirectView.as_view(pattern_name="caixa")),
    path("admin/", admin.site.urls),
    path(
        "login/",
        auth_views.LoginView.as_view(template_name="vendas/login.html"),
        name="login",
    ),
    path("logout/", auth_views.LogoutView.as_view(), name="logout"),
    path("caixa/", include("vendas.urls")),
    path("clientes/", include("clientes.urls")),
    path("painel/", vendas_views.painel, name="painel"),
]