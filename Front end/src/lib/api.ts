import { supabase } from './supabase'

const BASE = (process.env.NEXT_PUBLIC_API_URL ?? '').replace(/\/$/, '') + '/api/v1'

export class ApiError extends Error {
  constructor(public status: number, message: string) { super(message) }
}

export async function api<T = unknown>(path: string, init: RequestInit = {}): Promise<T> {
  const { data: { session } } = await supabase.auth.getSession()
  const headers = new Headers(init.headers)
  if (session?.access_token) headers.set('Authorization', `Bearer ${session.access_token}`)
  if (init.body && !(init.body instanceof FormData)) headers.set('Content-Type', 'application/json')

  let res: Response
  try {
    res = await fetch(BASE + path, { ...init, headers })
  } catch {
    throw new ApiError(0, 'Sem conexão com o servidor. Verifique sua internet.')
  }
  if (res.status === 204) return undefined as T
  const body = await res.json().catch(() => ({}))
  if (!res.ok) {
    const detail = typeof body.detail === 'string' ? body.detail : 'Não foi possível concluir a operação.'
    throw new ApiError(res.status, detail)
  }
  return body as T
}

// ── Tipos espelhando o backend ────────────────────────────────────────────
export interface Documento {
  id: string
  tipo: string
  categoria_area: string
  numero_processo_ou_id: string | null
  data_identificada: string | null
  polo_ativo_ou_contratante: string[]
  polo_passivo_ou_contratado: string[]
  pedidos: string[]
  sintese: string
  status_leitura: 'Sucesso' | 'Falha'
  motivo_falha: string | null
  nome_arquivo: string | null
  paginas: number | null
  metodo_extracao: string | null
  texto_truncado: boolean
  tem_arquivo: boolean
  revisado: boolean
  revisado_em: string | null
  criado_em: string | null
  user_id: string | null
}

export interface DocumentoLista { itens: Documento[]; total: number; pagina: number; por_pagina: number }

export interface Estatisticas {
  total: number; sucesso: number; falha: number; revisao_pendente: number
  ultimos_7_dias: number; por_area: Record<string, number>; taxa_leitura: number
}

export interface Conta {
  user_id: string
  email: string
  escritorio_id: string
  escritorio_nome: string
  papel: 'dono' | 'operador'
  plano: { id: string; nome: string; preco_mensal_centavos: number; pecas_mes: number; operadores: number; historico_dias: number | null }
  uso: { pecas_mes: number; limite_pecas_mes: number; operadores: number; limite_operadores: number }
  assinatura_ativa: boolean
  stripe_disponivel: boolean
  contato_comercial_url: string
  convites: { id: string; escritorio_id: string; escritorio_nome: string }[]
}

export interface Membro { id: string; email: string; papel: string; status: string; user_id: string | null }
export interface Equipe { escritorio_nome: string; membros: Membro[]; limite_operadores: number }

export const AREAS = [
  'Cível', 'Trabalhista', 'Tributário', 'Criminal', 'Contratual',
  'Administrativo', 'Previdenciário', 'Família', 'Consumidor', 'Outros',
]

export const dataBR = (iso: string | null) => {
  if (!iso) return '—'
  // datas puras (YYYY-MM-DD) sem fuso para não "voltar um dia"
  const d = /^\d{4}-\d{2}-\d{2}$/.test(iso) ? new Date(iso + 'T12:00:00') : new Date(iso)
  return d.toLocaleDateString('pt-BR')
}
