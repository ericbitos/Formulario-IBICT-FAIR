# formulario/urls.py
from django.urls import path
from .views import (
    pagina_inicial,
    exibir_questionario,
    processar_submissao_final,
    pagina_final,
    exportar_respostas_pdf,
)

app_name = "formulario"

urlpatterns = [
    path("", pagina_inicial, name="pagina_inicial"),
    path("questionario/", exibir_questionario, name="exibir_questionario"),
    path("concluir/", processar_submissao_final, name="processar_submissao"),
    path("concluido/", pagina_final, name="pagina_final"),
    path("concluido/imprimir/", exportar_respostas_pdf, name="exportar_respostas_pdf"),
]