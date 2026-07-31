from django.contrib import admin
from .models import Categoria, Pergunta, OpcaoResposta, Submissao, Resposta


class OpcaoRespostaInline(admin.TabularInline):
    model = OpcaoResposta
    extra = 1
    fields = ('texto_opcao', 'ordem', 'pontos', 'feedback')


@admin.register(Pergunta)
class PerguntaAdmin(admin.ModelAdmin):
    list_display = ('texto_pergunta_curto', 'categoria', 'tipo_pergunta', 'ordem', 'eh_condicional')
    list_filter = ('categoria', 'tipo_pergunta', 'obrigatoria')
    search_fields = ('texto_pergunta',)
    inlines = [OpcaoRespostaInline]
    ordering = ('categoria', 'ordem')
    autocomplete_fields = ('depende_de',)

    fieldsets = (
        ("Informações Básicas", {
            'fields': ('categoria', 'texto_pergunta', 'tipo_pergunta', 'ordem', 'obrigatoria', 'texto_ajuda', 'placeholder', 'campo_identificacao')
        }),
        ("Lógica Condicional (Opcional)", {
            'fields': ('depende_de', 'resposta_gatilho'),
            'description': (
                "Preencha estes campos APENAS se esta pergunta deve aparecer somente quando outra "
                "pergunta for respondida de um jeito específico. "
                "Em 'Depende de', escolha a pergunta 'pai'. "
                "Em 'Resposta gatilho', digite EXATAMENTE o texto da opção que deve ativar esta pergunta "
                "(ex: 'Sim')."
            )
        }),
    )

    def texto_pergunta_curto(self, obj):
        return obj.texto_pergunta[:60] + "..." if len(obj.texto_pergunta) > 60 else obj.texto_pergunta
    texto_pergunta_curto.short_description = "Texto da Pergunta"

    def eh_condicional(self, obj):
        return bool(obj.depende_de)
    eh_condicional.short_description = "É condicional?"
    eh_condicional.boolean = True


@admin.register(Categoria)
class CategoriaAdmin(admin.ModelAdmin):
    list_display = ('nome', 'finalidade', 'ordem')
    list_filter = ('finalidade',)
    search_fields = ('nome',)
    ordering = ('ordem', 'nome')


@admin.register(OpcaoResposta)
class OpcaoRespostaAdmin(admin.ModelAdmin):
    list_display = ('texto_opcao', 'pergunta', 'pontos')
    search_fields = ('texto_opcao', 'pergunta__texto_pergunta')
    raw_id_fields = ('pergunta',)


class RespostaInline(admin.TabularInline):
    model = Resposta
    extra = 0
    fields = ('numero', 'pergunta', 'texto_resposta', 'opcoes_escolhidas')
    readonly_fields = ('numero', 'pergunta', 'texto_resposta', 'opcoes_escolhidas')
    can_delete = False
    ordering = ('numero',)

    def has_add_permission(self, request, obj=None):
        return False

    def opcoes_escolhidas(self, obj):
        return ", ".join(o.texto_opcao for o in obj.opcoes_selecionadas.all())
    opcoes_escolhidas.short_description = "Opções selecionadas"


@admin.register(Submissao)
class SubmissaoAdmin(admin.ModelAdmin):
    list_display = ('nome_instituicao', 'email_instituicao', 'score_total', 'criado_em')
    list_filter = ('criado_em',)
    search_fields = ('nome_instituicao', 'email_instituicao', 'link_repositorio')
    readonly_fields = ('nome_instituicao', 'email_instituicao', 'link_repositorio',
                       'score_total', 'scores_categorias', 'criado_em')
    inlines = [RespostaInline]
    ordering = ('-criado_em',)

    def has_add_permission(self, request):
        return False