from django.db import models

class Categoria(models.Model):
    FINALIDADES_CHOICES = [
        ("coleta", "Coleta de Dados"),
        ("avaliacao", "Avaliação"),
    ]
    nome = models.CharField(max_length=100)
    ordem = models.IntegerField(default=0, help_text="Ordem de exibição da categoria")
    finalidade = models.CharField(
        max_length=20, 
        choices=FINALIDADES_CHOICES, 
        default="coleta",
        help_text="Define se a categoria serve para Coleta de Dados ou Avaliação"
    )

    class Meta:
        ordering = ['ordem', 'nome']
        verbose_name = "Categoria"
        verbose_name_plural = "Categorias"

    def __str__(self):
        return f"{self.nome} ({self.get_finalidade_display()})"


class Pergunta(models.Model):
    TIPOS_PERGUNTA = [
        ("unica", "Única Escolha (Radio Buttons)"),
        ("multipla", "Múltipla Escolha (Checkboxes)"),
        ("texto", "Texto Aberto (Campo de Escrita)"),
    ]
    CAMPOS_IDENTIFICACAO = [
        ("", "Nenhum"),
        ("nome", "Nome da instituição"),
        ("email", "E-mail da instituição"),
        ("link", "Link do repositório"),
    ]
    categoria = models.ForeignKey(Categoria, on_delete=models.CASCADE, related_name="perguntas")
    texto_pergunta = models.TextField()
    tipo_pergunta = models.CharField(max_length=20, choices=TIPOS_PERGUNTA, default="unica")
    ordem = models.IntegerField(default=0, help_text="Ordem da pergunta dentro da categoria")
    obrigatoria = models.BooleanField(default=True, help_text="Se marcado, esta pergunta é obrigatória")
    texto_ajuda = models.TextField(blank=True, null=True, help_text="Texto explicativo que aparece em um tooltip")
    placeholder = models.CharField(
        max_length=255,
        blank=True,
        null=True,
        verbose_name="Placeholder do campo",
        help_text="Texto exibido como placeholder no campo de texto aberto. Se vazio, usa o padrão 'Digite a resposta aqui...'"
    )
    depende_de = models.ForeignKey(
        'self',
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="subperguntas",
        help_text="Se preenchido, esta pergunta só aparece se a pergunta pai for respondida com o gatilho"
    )
    resposta_gatilho = models.CharField(
        max_length=255,
        blank=True,
        help_text="Texto da opção que ativa esta pergunta (ex: 'Sim')"
    )
    campo_identificacao = models.CharField(
        max_length=20,
        choices=CAMPOS_IDENTIFICACAO,
        blank=True,
        default="",
        verbose_name="Campo de identificação",
        help_text="Se preenchido, a resposta desta pergunta alimenta a coluna correspondente na Submissão"
    )

    class Meta:
        ordering = ['ordem', 'id']
        verbose_name = "Pergunta"
        verbose_name_plural = "Perguntas"

    def __str__(self):
        return self.texto_pergunta[:60] + "..." if len(self.texto_pergunta) > 60 else self.texto_pergunta


class OpcaoResposta(models.Model):
    pergunta = models.ForeignKey(Pergunta, on_delete=models.CASCADE, related_name="opcoes")
    texto_opcao = models.CharField(max_length=255)
    pontos = models.IntegerField(default=0, verbose_name="Pontos desta alternativa")
    ordem = models.IntegerField(default=0, verbose_name="Ordem de exibição", help_text="Ordem exibição dentro da pergunta")
    feedback = models.TextField(
        blank=True,
        null=True,
        verbose_name="Feedback para esta opção",
        help_text="Mensagem mostrada na página de resultado quando o usuário escolher exatamente esta opção (ex: explicação, dica ou recomendação de melhoria)."
    )

    class Meta:
        ordering = ['ordem', 'id']
        verbose_name = "Opção de Resposta"
        verbose_name_plural = "Opções de Resposta"

    def __str__(self):
        return f"{self.texto_opcao} ({self.pontos} pts)"


class Submissao(models.Model):
    criado_em = models.DateTimeField(auto_now_add=True, verbose_name="Data de envio")
    nome_instituicao = models.CharField(max_length=255, blank=True, default="", verbose_name="Nome da instituição")
    email_instituicao = models.CharField(max_length=255, blank=True, default="", verbose_name="E-mail da instituição")
    link_repositorio = models.CharField(max_length=255, blank=True, default="", verbose_name="Link do repositório")
    score_total = models.IntegerField(default=0, verbose_name="Pontuação total (%)")
    scores_categorias = models.JSONField(default=dict, blank=True, verbose_name="Pontuação por categoria")

    class Meta:
        ordering = ['-criado_em']
        verbose_name = "Submissão"
        verbose_name_plural = "Submissões"

    def __str__(self):
        identificacao = self.nome_instituicao or self.email_instituicao or "Anônima"
        return f"{identificacao} — {self.criado_em:%d/%m/%Y %H:%M}"


class Resposta(models.Model):
    submissao = models.ForeignKey(Submissao, on_delete=models.CASCADE, related_name="respostas")
    pergunta = models.ForeignKey(
        Pergunta,
        on_delete=models.SET_NULL,
        null=True,
        related_name="respostas",
        help_text="Preservada mesmo se a pergunta for excluída (fica nula)"
    )
    numero = models.IntegerField(default=0, verbose_name="Número da resposta")
    texto_resposta = models.TextField(blank=True, default="", verbose_name="Resposta em texto")
    opcoes_selecionadas = models.ManyToManyField(OpcaoResposta, blank=True, related_name="respostas")

    class Meta:
        verbose_name = "Resposta"
        verbose_name_plural = "Respostas"
        constraints = [
            models.UniqueConstraint(fields=['submissao', 'numero'], name='unique_resposta_por_submissao')
        ]

    def __str__(self):
        return f"Resposta {self.numero} da submissão #{self.submissao_id}"