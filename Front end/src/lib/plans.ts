// Exibição dos planos. Os LIMITES reais são aplicados pelo backend em
// `Back end/app/plans.py` — mantenha os dois arquivos em sincronia.
export interface PlanoVitrine {
  id: 'gratuito' | 'profissional' | 'escritorio'
  nome: string
  preco: number // R$/mês
  destaque?: boolean
  resumo: string
  itens: string[]
}

export const PLANOS: PlanoVitrine[] = [
  {
    id: 'gratuito',
    nome: 'Gratuito',
    preco: 0,
    resumo: 'Para testar com peças reais.',
    itens: ['15 peças por mês', '1 operador', 'Histórico de 30 dias', 'PDF digital e escaneado'],
  },
  {
    id: 'profissional',
    nome: 'Profissional',
    preco: 149,
    resumo: 'Para o advogado autônomo.',
    itens: ['300 peças por mês', '1 operador', 'Histórico permanente', 'Fila de revisão', 'Exportação CSV', 'PDF original arquivado'],
  },
  {
    id: 'escritorio',
    nome: 'Escritório',
    preco: 449,
    destaque: true,
    resumo: 'Para equipes que triam em volume.',
    itens: ['1.500 peças por mês', 'Até 10 operadores', 'Histórico compartilhado da equipe', 'Tudo do Profissional', 'Suporte prioritário'],
  },
]

export const brl = (v: number) =>
  v === 0 ? 'Grátis' : v.toLocaleString('pt-BR', { style: 'currency', currency: 'BRL', maximumFractionDigits: 0 })
