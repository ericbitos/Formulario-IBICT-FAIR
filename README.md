# Avaliação do Estado de Preservação de Dados de Pesquisa

Aplicação Django para avaliar o estado de preservação dos dados de pesquisa de Instituições de Ensino e Pesquisa brasileiras que possuam repositórios institucionais ou de dados.

Desenvolvido para o **IBICT** (Instituto Brasileiro de Informação em Ciência e Tecnologia).

## Funcionalidades

- Questionário com perguntas condicionais (exibição depende da resposta anterior)
- Três tipos de pergunta: única escolha, múltipla escolha e texto aberto
- Placeholder customizável para campos de texto aberto (configurável no admin)
- Botão de informação (i) ao lado da pergunta quando texto de ajuda é preenchido no admin
- Categorias com duas finalidades: coleta de dados e avaliação
- Cálculo de pontuação por categoria com feedback visual e círculo de score
- Salvamento do relatório diretamente em PDF sem abrir página extra
- Salvamento de rascunho no navegador (localStorage)
- Painel admin Django para gerenciar categorias, perguntas e opções

## Requisitos

- Python 3.10+
- Django 6.0+

## Instalação

```bash
# Clone o repositório
git clone <url-do-repositorio>
cd formulario-ibict

# Crie e ative um ambiente virtual
python -m venv venv
venv\Scripts\activate  # Windows
# source venv/bin/activate  # Linux/Mac

# Instale as dependências
pip install -r requirements.txt

# Configure o banco de dados (copie .env.example para .env e ajuste a URL)
# DATABASE_URL=postgres://usuario:senha@host:5432/nome_do_banco

# Execute as migrações
python manage.py migrate

# Crie um superusuário para o admin
python manage.py createsuperuser

# Inicie o servidor de desenvolvimento
python manage.py runserver
```

Acesse [http://localhost:8000](http://localhost:8000) para iniciar o questionário.

## Deploy no Render

### Pré-requisitos

- Conta no [Render](https://render.com)
- PostgreSQL no Render (Database → New PostgreSQL) ou externo (Neon, Supabase, etc.)

### Deploy via Blueprint

1. No dashboard do Render: **New + → Blueprint**
2. Conecte o repositório `Formulario-IBICT-FAIR`
3. Preencha as variáveis pedidas:

| Variável | Descrição |
|----------|-----------|
| `DATABASE_URL` | Connection string do PostgreSQL |
| `DJANGO_SUPERUSER_USERNAME` | Login do admin |
| `DJANGO_SUPERUSER_EMAIL` | Email do admin |
| `DJANGO_SUPERUSER_PASSWORD` | Senha do admin |

4. **Apply** — o build roda automaticamente e cria o superusuário

### URL do banco: interna vs externa

| Contexto | URL | SSL |
|----------|-----|-----|
| App no Render → banco no Render | **Interna** (`postgresql://...@host-interno/...`) | Não precisa |
| Seu PC → banco no Render | **Externa** (`postgresql://...@host-external.render.com/...`) | `?sslmode=require` |

Use a URL **interna** no `DATABASE_URL` do web service para máxima performance (tráfego na rede interna do Render).

### Como trocar de banco depois

1. Crie/configure o novo PostgreSQL
2. No dashboard do Render: serviço → **Environment** → edite `DATABASE_URL`
3. O Render redeploya automaticamente — o `loaddata` no build recria as perguntas e opções

> O fixture `dados_formulario.json` contém todo o questionário (categorias, perguntas, opções) e é carregado a cada deploy. Submissões de usuários ficam no banco anterior e não migram automaticamente.

## Uso

### Admin

Gerencie categorias, perguntas e opções de resposta em `/admin/`. Cada pergunta pode ter:
- **Texto de ajuda**: exibe um botão `i` ao lado da pergunta no formulário
- **Placeholder**: texto personalizado para o campo de texto aberto
- **Dependência condicional**: a pergunta só aparece se uma opção-gatilho for selecionada

### Estrutura de Perguntas

- **Categoria**: agrupa perguntas por tema, com finalidade de coleta ou avaliação.
- **Pergunta**: pode ter dependência de outra pergunta (só aparece se uma opção-gatilho for selecionada).
- **Opção de Resposta**: cada opção possui pontuação e feedback opcional exibido no resultado.

### Resultados

Após submeter o questionário, o sistema calcula a pontuação por categoria e total, destacando respostas que atingiram a pontuação máxima e exibindo feedbacks das opções selecionadas. O relatório pode ser salvo em PDF clicando em "Salvar Relatório" — o diálogo de impressão do navegador permite salvar como PDF diretamente.

## Estrutura do Projeto

```
├── core/                    # Configuração do projeto Django
│   ├── settings.py
│   ├── urls.py
│   └── wsgi.py
├── formulario/              # Aplicação principal
│   ├── models.py            # Categoria, Pergunta, OpcaoResposta, Submissao, Resposta
│   ├── views.py             # Lógica do questionário e resultados
│   ├── urls.py              # Rotas da aplicação
│   ├── admin.py             # Configuração do admin
│   ├── migrations/          # Migrações do banco
│   └── templates/           # Templates HTML
├── manage.py
└── requirements.txt
```

## Tecnologias

- [Django](https://www.djangoproject.com/) 6.0+
- [Bootstrap](https://getbootstrap.com/) 5.3 (via CDN)
- PostgreSQL (configurado via `DATABASE_URL` no `.env`)

## Licença

Uso interno IBICT.
