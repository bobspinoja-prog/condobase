# CondoBase Backend Enterprise

API central do CondoBase Platform. Desktop, Web, PWA Mobile e futuras integracoes devem consumir esta API; nenhum cliente acessa o PostgreSQL diretamente.

## Stack

- Python 3.12
- FastAPI
- PostgreSQL
- SQLAlchemy 2
- Alembic
- Pydantic v2
- JWT com access token e refresh token persistido
- bcrypt
- Docker e Docker Compose
- Uvicorn
- python-dotenv
- logging estruturado
- Pytest e HTTPX

## Rodar com Docker

```bash
cd backend
copy .env.example .env
docker compose up --build
```

A API abre em:

```text
http://localhost:8000/docs
```

## Rodar local

```bash
cd backend
copy .env.example .env
docker compose up -d postgres
python -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt
alembic upgrade head
uvicorn app.main:app --reload
```

Em desenvolvimento, `AUTO_CREATE_TABLES=true` tambem cria tabelas ao iniciar a API. Em ambiente controlado, prefira `alembic upgrade head`.

## Primeiro administrador

Fluxo oficial:

```bash
curl http://localhost:8000/setup/status
```

Se `can_create_first_admin=true`:

```bash
curl -X POST http://localhost:8000/setup/create-admin ^
  -H "Content-Type: application/json" ^
  -d "{\"name\":\"Administrador CondoBase\",\"email\":\"admin@condobase.local\",\"password\":\"admin123\",\"organization_name\":\"Organizacao principal\"}"
```

Depois que existir um admin ativo, o endpoint de setup fica bloqueado. Os aliases antigos `/auth/bootstrap/status` e `/auth/bootstrap/admin` continuam disponiveis por compatibilidade.

## Variaveis

```env
DATABASE_URL=postgresql+psycopg2://condobase:condobase@localhost:5432/condobase
SECRET_KEY=troque-esta-chave-em-producao-com-pelo-menos-32-caracteres
ENVIRONMENT=development
LOG_LEVEL=INFO
ACCESS_TOKEN_EXPIRE_MINUTES=60
REFRESH_TOKEN_EXPIRE_MINUTES=10080
AUTO_CREATE_TABLES=true
ENABLE_DEV_DEFAULT_ADMIN=false
DEFAULT_ORGANIZATION_NAME=Organizacao principal
DEFAULT_ADMIN_EMAIL=admin@condobase.local
DEFAULT_ADMIN_PASSWORD=admin123
BACKUP_DIR=backups
BACKUP_RETENTION_DAYS=30
AUTO_BACKUP_ENABLED=false
AUTO_BACKUP_INTERVAL_HOURS=24
MAX_IMPORT_BYTES=10485760
CORS_ORIGINS=*
ALLOWED_HOSTS=*
SECURITY_HEADERS_ENABLED=true
RATE_LIMIT_ENABLED=true
RATE_LIMIT_REQUESTS=240
RATE_LIMIT_WINDOW_SECONDS=60
LOGIN_RATE_LIMIT_REQUESTS=10
LOGIN_RATE_LIMIT_WINDOW_SECONDS=60
```

Em `ENVIRONMENT=production`, a API recusa iniciar com `SECRET_KEY` fraca, `CORS_ORIGINS=*` ou `ALLOWED_HOSTS=*`.

## Modelo

Entidades principais:

- `Organization`
- `Condominium`
- `Unit`
- `User`
- `Role`
- `AuditLog`
- `RefreshToken`
- `SystemSettings`

As entidades criticas possuem `public_id` UUID para uso externo futuro. A API preserva o `id` numerico atual para compatibilidade com o desktop ja conectado.

Status de unidades aceitos pela API: `ativo`, `inativo`, `alugado`, `vazio`, `reservado`, `em_obra` e `em_revisao`.

## Permissoes

- `admin`: administra usuarios, organizacoes, condominios, unidades, auditoria, backups e configuracoes.
- `engenharia`: cadastra, edita, importa e exporta unidades.
- `consulta`: visualiza, pesquisa e consulta dashboard.

O RBAC e validado no backend.

## Endpoints

Setup:

- `GET /setup/status`
- `POST /setup/create-admin`

Auth:

- `POST /auth/login`
- `POST /auth/logout`
- `POST /auth/refresh`
- `GET /auth/me`

Users:

- `GET /users`
- `GET /users/{id}`
- `POST /users`
- `PUT /users/{id}`
- `PATCH /users/{id}/status`
- `DELETE /users/{id}`

Organizations:

- `GET /organizations`
- `GET /organizations/{id}`
- `POST /organizations`
- `PUT /organizations/{id}`
- `DELETE /organizations/{id}`

Condominiums:

- `GET /condominiums`
- `GET /condominiums/{id}`
- `POST /condominiums`
- `PUT /condominiums/{id}`
- `DELETE /condominiums/{id}`

Units:

- `GET /units`
- `GET /units/{id}`
- `POST /units`
- `PUT /units/{id}`
- `DELETE /units/{id}`
- `GET /units/search`

Imports:

- `POST /imports/units/excel`
- `POST /imports/units/excel/preview`

Envie o `.xlsx` como corpo bruto da requisicao. Use `condominium_id` e `update_existing` por query quando a planilha nao tiver coluna `Condominio`:

```bash
curl -X POST "http://localhost:8000/imports/units/excel?condominium_id=1&update_existing=true" ^
  -H "Authorization: Bearer TOKEN" ^
  -H "Content-Type: application/vnd.openxmlformats-officedocument.spreadsheetml.sheet" ^
  --data-binary "@unidades.xlsx"
```

Exports:

- `GET /exports/units.csv`
- `GET /exports/units.xlsx`

Apenas `admin` e `engenharia` podem exportar. Cada exportacao e auditada com formato e tamanho.

Backups:

- `POST /backups`
- `GET /backups/{filename}`
- `GET /backups/{filename}/verify`

Backups sao JSON, possuem arquivo `.sha256` ao lado e retornam `checksum_sha256`.

Audit:

- `GET /audit/logs`

Dashboard:

- `GET /dashboard/summary`

## Pesquisa

`GET /units/search` aceita busca ampla via `q` e filtros especificos por condominio, quadra, lote, rua, numero, morador, proprietario, locador, telefone, e-mail, observacoes e status.

Exemplos:

```text
/units/search?q=A 125
/units/search?q=A-125
/units/search?q=Rua Palmeiras
/units/search?resident_name=Joao
```

## Seguranca e operacao

- Senhas com bcrypt.
- Access token JWT curto.
- Refresh token JWT persistido em `refresh_tokens`.
- Refresh token e rotacionado a cada uso.
- Logout revoga sessao atual ou todas as sessoes.
- Request ID em todas as respostas.
- Middleware registra metodo, path, status, tempo de resposta e IP.
- Tratamento global padroniza erros sem stack trace.
- CORS configuravel por `CORS_ORIGINS`.
- Trusted hosts por `ALLOWED_HOSTS`.
- Headers de seguranca ativados por padrao.
- Rate limit em memoria para API e login.
- Auditoria registra acoes relevantes, IP, entidade e valores antes/depois quando aplicavel.
- Tentativas de login invalidas sao auditadas sem enumerar usuarios.

## Deploy

Use `backend/.env.production.example` como base e rode as migrations:

```bash
cd backend
alembic upgrade head
```

O compose de producao com Nginx fica em `deploy/docker-compose.prod.yml`.

## Testes

```bash
cd backend
python -m pytest
```

## Migrations

```bash
alembic revision --autogenerate -m "descricao"
alembic upgrade head
```
