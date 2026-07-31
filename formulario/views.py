from django.shortcuts import render, redirect, get_object_or_404
from django.contrib import messages
from django.db import transaction
from .models import Categoria, Pergunta, OpcaoResposta, Submissao, Resposta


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
    resultado = _calcular_resultado(request)
    _salvar_submissao(respostas, resultado)
    messages.success(request, "Diagnóstico concluído com sucesso!")
    return redirect("formulario:pagina_final")


def _cor_faixa(score):
    if score <= 30:
        return "#dc3545"
    if score <= 80:
        return "#e0a800"
    return "#198754"


def _salvar_submissao(respostas, resultado):
    identificacao = {"nome": "", "email": "", "link": ""}
    for pergunta in Pergunta.objects.exclude(campo_identificacao=""):
        valor = respostas.get(f"pergunta_{pergunta.id}")
        if isinstance(valor, str):
            identificacao[pergunta.campo_identificacao] = valor.strip()

    perguntas_por_ordem = []
    for cat in Categoria.objects.order_by("ordem"):
        perguntas_por_ordem.extend(cat.perguntas.order_by("ordem"))

    with transaction.atomic():
        submissao = Submissao.objects.create(
            nome_instituicao=identificacao["nome"],
            email_instituicao=identificacao["email"],
            link_repositorio=identificacao["link"],
            score_total=resultado["score_total"],
            scores_categorias={c["nome"]: c["score"] for c in resultado["categories_resultado"]},
        )

        numero = 0
        for pergunta in perguntas_por_ordem:
            bruta = respostas.get(f"pergunta_{pergunta.id}")
            if bruta is None or bruta == [] or (isinstance(bruta, str) and not bruta.strip()):
                continue

            numero += 1
            resposta = Resposta.objects.create(submissao=submissao, pergunta=pergunta, numero=numero)
            if pergunta.tipo_pergunta == "texto":
                resposta.texto_resposta = bruta if isinstance(bruta, str) else ""
                resposta.save(update_fields=["texto_resposta"])
            else:
                ids = bruta if isinstance(bruta, list) else [bruta]
                opcoes = [o for o in pergunta.opcoes.all() if str(o.id) in ids]
                resposta.opcoes_selecionadas.set(opcoes)

    return submissao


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
                "score": score_cat,
                "cor": _cor_faixa(score_cat),
            })

    score_total = 0
    if pontos_maximos_total > 0:
        score_total = round((pontos_obtidos_total / pontos_maximos_total) * 100)

    return {
        "score_total": score_total,
        "cor_total": _cor_faixa(score_total),
        "categories_resultado": categories_resultado,
    }


def pagina_final(request):
    context = _calcular_resultado(request)
    return render(request, "formulario/final.html", context)