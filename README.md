# Leitor ADV

Triagem automática de peças jurídicas. O escritório envia PDFs (digitais ou escaneados) e recebe tipo, área, partes, número do processo, pedidos e síntese. O que a IA não lê com segurança vai para uma **fila de revisão humana**, com o PDF original ao lado.

| Pasta | Stack | Deploy |
|---|---|---|
| `Back end/` | FastAPI · pypdf + Tesseract · LLM compatível com OpenAI (Groq) · Supabase · Stripe | Railway (Dockerfile ou Nixpacks) |
| `Front end/` | Next.js 14 · Tailwind · GSAP · Supabase Auth | Vercel |

## Colocar no ar (ordem)

### 1. Supabase
1. Abra **SQL Editor** e rode `Back end/supabase_schema.sql` inteiro. Ele é idempotente: serve para banco novo e para o banco antigo. Cria escritórios, membros, as colunas novas, as políticas RLS e o bucket privado `pecas`.
2. Em **Authentication → URL Configuration**: Site URL = domínio do front; adicione `https://SEU-FRONT/app` e `https://SEU-FRONT/reset-password` em Redirect URLs.
3. Copie a **service_role key** (Settings → API). Ela vai **só** no backend.

### 2. Backend (Railway)
Variáveis (modelo em `Back end/.env.example`):

| Variável | Obrigatória | Observação |
|---|---|---|
| `LLM_API_KEY` | sim | chave da Groq (aceita `OPENAI_API_KEY` por compatibilidade) |
| `LLM_MODEL` | não | padrão `llama-3.3-70b-versatile` |
| `SUPABASE_URL` / `SUPABASE_SERVICE_KEY` | sim | service_role (aceita `SUPABASE_KEY` antigo) |
| `CORS_ORIGINS` | sim | domínio(s) do front, separados por vírgula |
| `FRONTEND_URL` | sim | usado nos retornos do Stripe |
| `CONTATO_COMERCIAL_URL` | sim | WhatsApp/e-mail; usado quando o Stripe está desligado |
| `STRIPE_*` | não | ver seção Stripe |

Saúde: `GET /health`. Documentação interativa: `/docs`.

### 3. Frontend (Vercel)
`NEXT_PUBLIC_SUPABASE_URL`, `NEXT_PUBLIC_SUPABASE_ANON_KEY`, `NEXT_PUBLIC_API_URL` (URL do Railway, sem `/api/v1`).

### 4. Stripe (opcional, liga a cobrança automática)
1. Crie dois produtos com preço **recorrente mensal em BRL**: Profissional (R$ 149) e Escritório (R$ 449). Copie os `price_...` para `STRIPE_PRICE_PROFISSIONAL` e `STRIPE_PRICE_ESCRITORIO`.
2. Webhook → endpoint `https://SEU-BACKEND/api/v1/billing/webhook` com os eventos `checkout.session.completed`, `customer.subscription.updated` e `customer.subscription.deleted`. Copie o signing secret para `STRIPE_WEBHOOK_SECRET`.
3. Ative o **Customer Portal** (Settings → Billing → Customer portal).

Sem Stripe, o botão "Assinar" abre `CONTATO_COMERCIAL_URL`, e você muda o plano à mão:
```sql
update escritorios set plano = 'escritorio' where id = '<id>';
```

## Planos
A fonte da verdade é `Back end/app/plans.py` (limites aplicados pelo servidor). A vitrine fica em `Front end/src/lib/plans.ts`: mantenha os dois iguais.

| Plano | Preço | Peças/mês | Operadores | Histórico |
|---|---|---|---|---|
| Gratuito | R$ 0 | 15 | 1 | 30 dias |
| Profissional | R$ 149 | 300 | 1 | permanente |
| Escritório | R$ 449 | 1.500 | 10 | permanente |

## Desenvolvimento
```bash
# backend
cd "Back end" && python -m venv .venv && . .venv/bin/activate
pip install -r requirements.txt pytest httpx reportlab
cp .env.example .env   # preencha
pytest                 # 22 testes, sem rede
uvicorn app.main:app --reload

# frontend
cd "Front end" && npm ci && cp .env.local.example .env.local && npm run dev
```

## Segurança (resumo)
- Toda rota de dados exige `Authorization: Bearer <token do Supabase>`; o backend valida o token e resolve o escritório.
- O backend usa a service_role e **sempre** filtra por `escritorio_id`. O RLS é a segunda tranca, caso a chave anon seja usada direto.
- PDFs ficam em bucket privado; o download é feito por URL assinada que vale 2 minutos.
- Exclusão de peça e de conta apaga o registro e o arquivo (LGPD).
