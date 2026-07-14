# CondoBase Cloud

Aplicacao Web/PWA do CondoBase. Este frontend consome exclusivamente a API FastAPI em `backend/`; nao acessa PostgreSQL diretamente.

```text
Next.js / PWA
      |
API HTTP autenticada
      |
FastAPI CondoBase
      |
PostgreSQL
```

## Stack

- Next.js App Router
- React
- TypeScript
- Tailwind CSS
- TanStack Query
- React Hook Form
- Zod
- Axios
- PWA com `manifest.json` e service worker
- ESLint e Prettier

## Configuracao

Crie o arquivo `.env.local`:

```env
NEXT_PUBLIC_CONDOBASE_API_URL=http://localhost:8000
```

A API precisa estar ativa antes do login:

```bash
cd ../backend
docker compose up -d postgres
alembic upgrade head
uvicorn app.main:app --reload
```

## Rodar em desenvolvimento

```bash
cd frontend-web
npm install
npm run dev
```

A aplicacao abre em:

```text
http://localhost:3000
```

## Build e validacao

```bash
npm test
npm run typecheck
npm run lint
npm run build
```

## Fluxo inicial

Ao abrir, o Web chama `GET /setup/status`.

- Se nao existir admin, a tela inicial libera `Cadastrar Administrador`.
- O cadastro chama `POST /setup/create-admin`.
- Depois da criacao, o cadastro publico fica bloqueado e o uso passa a ser por login.
- O login usa `POST /auth/login`, carrega o usuario com `GET /auth/me` e renova sessao via `POST /auth/refresh`.

## Perfis

- `admin`: dashboard, unidades, usuarios, importacao, exportacao e ajustes.
- `engenharia`: dashboard, unidades, cadastro/edicao, importacao e exportacao.
- `consulta`: dashboard, pesquisa e visualizacao.

O frontend aplica RBAC para UX, mas o backend continua sendo a autoridade final.

## Modulos

- `/dashboard`: resumo de unidades com refetch automatico.
- `/units`: busca, filtros, listagem responsiva, cadastro, edicao, detalhes e desativacao.
- `/users`: gestao de usuarios somente para Admin.
- `/import`: pre-visualizacao e upload Excel para a API.
- `/export`: download Excel/CSV.
- `/settings`: URL da API e informacoes de PWA.

## Status de unidades

Valores enviados para a API:

- `ativo`
- `inativo`
- `alugado`
- `vazio`
- `reservado`
- `em_obra`
- `em_revisao`

Na interface, `em_obra` aparece como `em obra`.

## PWA

Arquivos principais:

- `public/manifest.json`
- `public/sw.js`
- `public/icons/icon.svg`
- `public/icons/logo-small.svg`
- `public/icons/logo-horizontal.svg`

O service worker e registrado apenas em producao. Para instalacao real em Android, iOS e desktop, publique em HTTPS.

## Deploy futuro

Configure `NEXT_PUBLIC_CONDOBASE_API_URL` para apontar para a API FastAPI publicada. O backend deve liberar a origem do frontend em `CORS_ORIGINS`.

Para build containerizado:

```bash
docker build -t condobase-web --build-arg NEXT_PUBLIC_CONDOBASE_API_URL=https://api.condobase.com.br .
```

O `next.config.mjs` usa `output: "standalone"` para imagem Docker menor.

## Observacao deste ambiente

Nesta maquina, `node` e `npm` nao estao instalados. Por isso, a estrutura foi criada e revisada estaticamente, mas `npm install`, `npm run typecheck`, `npm run lint` e `npm run build` precisam ser executados depois que Node.js estiver instalado.
