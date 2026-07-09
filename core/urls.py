# core/urls.py
from django.contrib import admin
from django.urls import path, include

urlpatterns = [
    path("admin/", admin.site.urls),
    path("", include("formulario.urls")),  # Inclui todas as URLs do app na raiz do site
]