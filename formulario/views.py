from django.shortcuts import render, redirect, get_object_or_404
from django.contrib import messages
from .models import Categoria, Pergunta, OpcaoResposta


def pagina_inicial(request):
    return render(request, "formulario/index.html")


def exibir_questionario(request):
    categorias = Categoria.objects.prefetch_related('perguntas__opcoes').all()
    context = {"categorias": categorias}
    return render(request, "formulario/questionario.html", context)


def processar_submissao_final(request):
    if request.method != "POST":
        return redirect("formulario:exibir_questionario")

    respostas = {}
    for chave in request.POST:
        if chave == "csrfmiddlewaretoken":
            continue
        if chave.endswith("[]"):
            nome_real = chave[:-2]
            respostas[nome_real] = request.POST.getlist(chave)
        else:
            respostas[chave] = request.POST.get(chave)

    request.session["respostas_usuario"] = respostas
    messages.success(request, "Diagnóstico concluído com sucesso!")
    return redirect("formulario:pagina_final")


def _calcular_resultado(request):
    respostas = request.session.get("respostas_usuario", {})

    categorias_avaliacao = Categoria.objects.filter(
        finalidade="avaliacao"
    ).prefetch_related('perguntas__opcoes')

    categories_resultado = []
    pontos_obtidos_total = 0
    pontos_maximos_total = 0

    for cat in categorias_avaliacao:
        perguntas_resultado = []
        pontos_obtidos_cat = 0
        pontos_maximos_cat = 0

        for pergunta in cat.perguntas.all():
            if pergunta.depende_de:
                chave_pai = f"pergunta_{pergunta.depende_de.id}"
                resposta_pai = respostas.get(chave_pai)
                if not resposta_pai:
                    continue
                ids_pai = resposta_pai if isinstance(resposta_pai, list) else [resposta_pai]
                opcoes_pai = OpcaoResposta.objects.filter(id__in=ids_pai)
                textos_pai = [o.texto_opcao.strip().lower() for o in opcoes_pai]
                if pergunta.resposta_gatilho.strip().lower() not in textos_pai:
                    continue

            opcoes = list(pergunta.opcoes.all())
            if not opcoes:
                continue

            chave = f"pergunta_{pergunta.id}"
            resposta_bruta = respostas.get(chave)

            if resposta_bruta is None:
                ids_selecionados = []
            elif isinstance(resposta_bruta, list):
                ids_selecionados = resposta_bruta
            else:
                ids_selecionados = [resposta_bruta]

            opcoes_selecionadas = [o for o in opcoes if str(o.id) in ids_selecionados]
            pontos_obtidos = sum(o.pontos for o in opcoes_selecionadas)

            if pergunta.tipo_pergunta == "multipla":
                pontos_maximo_pergunta = sum(o.pontos for o in opcoes if o.pontos > 0)
            else:
                pontos_maximo_pergunta = max(o.pontos for o in opcoes)

            if pontos_maximo_pergunta <= 0:
                continue

            opcao_recomendada = max(opcoes, key=lambda o: o.pontos)

            pontos_obtidos_cat += pontos_obtidos
            pontos_maximos_cat += pontos_maximo_pergunta

            if opcoes_selecionadas:
                resposta_usuario_texto = ", ".join(o.texto_opcao for o in opcoes_selecionadas)
            else:
                resposta_usuario_texto = "Não respondida"

            feedbacks = [
                o.feedback.strip()
                for o in opcoes_selecionadas
                if o.feedback and o.feedback.strip()
            ]

            perguntas_resultado.append({
                "texto": pergunta.texto_pergunta,
                "resposta_usuario": resposta_usuario_texto,
                "foi_maxima": bool(opcoes_selecionadas) and pontos_obtidos >= pontos_maximo_pergunta,
                "resposta_correta": opcao_recomendada.texto_opcao,
                "feedbacks": feedbacks,
            })

        # Score por categoria
        score_cat = 0
        if pontos_maximos_cat > 0:
            score_cat = round((pontos_obtidos_cat / pontos_maximos_cat) * 100)

        pontos_obtidos_total += pontos_obtidos_cat
        pontos_maximos_total += pontos_maximos_cat

        if perguntas_resultado:
            categories_resultado.append({
                "nome": cat.nome,
                "perguntas": perguntas_resultado,
                "score": score_cat,  # ← novo campo
            })

    score_total = 0
    if pontos_maximos_total > 0:
        score_total = round((pontos_obtidos_total / pontos_maximos_total) * 100)

    return {
        "score_total": score_total,
        "categories_resultado": categories_resultado,
    }


def pagina_final(request):
    context = _calcular_resultado(request)
    return render(request, "formulario/final.html", context)


def exportar_respostas_pdf(request):
    context = _calcular_resultado(request)
    return render(request, "formulario/impressao.html", context)