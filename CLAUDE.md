# CLAUDE.md — Leitor ADV

SaaS de triagem de peças jurídicas (marca: Agência Borges). Leia o README para deploy.

## Mapa
- `Back end/app/routers/documents.py`: upload, listagem, revisão, download, exclusão
- `Back end/app/routers/account.py`: /me, equipe, convites, Stripe, exclusão de conta
- `Back end/app/services/`: `ocr_service` (texto nativo → OCR por página), `llm_service` (prompt + validação), `db_service`, `tenancy` (escritórios/membros), `storage_service`, `billing_service`
- `Back end/app/plans.py` ↔ `Front end/src/lib/plans.ts`: **mudou um, mude o outro**
- `Front end/src/lib/api.ts`: cliente HTTP + tipos; `useConta.tsx`: guarda de rota + conta
- `Front end/src/app/app/*`: área logada (layout protegido)

## Regras invioláveis
1. Toda query no backend filtra por `ctx.escritorio_id`: o cliente Supabase é service_role e ignora o RLS.
2. O front **não** lê tabelas do Supabase direto; usa a API. O Supabase no navegador é só autenticação.
3. Falha de leitura **nunca** é descartada: vira `status_leitura='Falha'` + `motivo_falha` e entra na fila de revisão.
4. Não prometa na landing nada que o backend não aplica.
5. Mudança de esquema: edite `supabase_schema.sql` de forma idempotente (`if not exists`).

## Comandos
- Testes backend: `cd "Back end" && pytest`
- Build front: `cd "Front end" && npm run build`
- Textos da interface em pt-BR, tom direto e técnico.
