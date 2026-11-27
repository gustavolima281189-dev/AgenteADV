'use client'

import { useCallback, useEffect, useRef, useState, DragEvent } from 'react'
import Link from 'next/link'
import { api, ApiError, AREAS, dataBR, Documento, DocumentoLista, Estatisticas } from '@/lib/api'
import { useConta } from '@/lib/useConta'
import { useToast } from '@/components/ui/Toast'
import PageHeader from '@/components/PageHeader'
import KpiCard from '@/components/ui/KpiCard'
import Badge from '@/components/ui/Badge'
import Modal from '@/components/ui/Modal'
import EmptyState from '@/components/ui/EmptyState'
import Button from '@/components/ui/Button'
import DocumentoDetalhe, { AREA_COR, StatusBadge } from '@/components/DocumentoDetalhe'

const POR_PAGINA = 25
const ICON_DOC = 'M9 12h6m-6 4h6m2 5H7a2 2 0 01-2-2V5a2 2 0 012-2h5.586a1 1 0 01.707.293l5.414 5.414a1 1 0 01.293.707V19a2 2 0 01-2 2z'
const Ic = ({ d }: { d: string }) => <svg className="w-4 h-4" fill="none" viewBox="0 0 24 24" stroke="currentColor" strokeWidth={1.5}><path strokeLinecap="round" strokeLinejoin="round" d={d} /></svg>

interface ItemFila { nome: string; estado: 'aguardando' | 'processando' | 'ok' | 'erro'; msg?: string }

export default function Workspace() {
  const { conta, recarregar } = useConta()
  const toast = useToast()

  const [stats, setStats] = useState<Estatisticas | null>(null)
  const [docs, setDocs] = useState<Documento[]>([])
  const [total, setTotal] = useState(0)
  const [pagina, setPagina] = useState(1)
  const [carregando, setCarregando] = useState(true)
  const [aba, setAba] = useState<'todas' | 'revisao'>('todas')
  const [busca, setBusca] = useState('')
  const [buscaAplicada, setBuscaAplicada] = useState('')
  const [area, setArea] = useState('')
  const [status, setStatus] = useState('')
  const [selecionado, setSelecionado] = useState<Documento | null>(null)
  const [ultimo, setUltimo] = useState<Documento | null>(null)
  const [fila, setFila] = useState<ItemFila[]>([])
  const [arrastando, setArrastando] = useState(false)
  const [exportando, setExportando] = useState(false)
  const inputRef = useRef<HTMLInputElement>(null)
  const processando = fila.some(f => f.estado === 'processando' || f.estado === 'aguardando')

  // debounce da busca
  useEffect(() => { const t = setTimeout(() => setBuscaAplicada(busca), 350); return () => clearTimeout(t) }, [busca])

  const params = useCallback((p: number, por = POR_PAGINA) => {
    const s = new URLSearchParams({ pagina: String(p), por_pagina: String(por) })
    if (buscaAplicada) s.set('q', buscaAplicada)
    if (area) s.set('area', area)
    if (status) s.set('status', status)
    if (aba === 'revisao') s.set('revisao', 'true')
    return s.toString()
  }, [buscaAplicada, area, status, aba])

  const carregar = useCallback(async (p = 1) => {
    setCarregando(true)
    try {
      const r = await api<DocumentoLista>(`/documents?${params(p)}`)
      setDocs(prev => (p === 1 ? r.itens : [...prev, ...r.itens]))
      setTotal(r.total); setPagina(p)
    } catch (e) { toast(e instanceof Error ? e.message : 'Erro ao carregar histórico', 'erro') }
    finally { setCarregando(false) }
  }, [params, toast])

  const carregarStats = useCallback(async () => {
    try { setStats(await api<Estatisticas>('/documents/stats')) } catch { /* KPIs são secundários */ }
  }, [])

  useEffect(() => { carregar(1) }, [carregar])
  useEffect(() => { carregarStats() }, [carregarStats])

  const enviar = async (arquivos: File[]) => {
    const pdfs = arquivos.filter(f => f.type === 'application/pdf' || f.name.toLowerCase().endsWith('.pdf'))
    if (pdfs.length < arquivos.length) toast('Arquivos que não são PDF foram ignorados.', 'erro')
    if (!pdfs.length) return
    setFila(pdfs.map(f => ({ nome: f.name, estado: 'aguardando' })))
    for (let i = 0; i < pdfs.length; i++) {
      setFila(q => q.map((x, j) => (j === i ? { ...x, estado: 'processando' } : x)))
      const fd = new FormData(); fd.append('file', pdfs[i])
      try {
        const d = await api<Documento>('/documents/upload', { method: 'POST', body: fd })
        setUltimo(d)
        setFila(q => q.map((x, j) => (j === i ? { ...x, estado: 'ok' } : x)))
      } catch (e) {
        const msg = e instanceof Error ? e.message : 'Erro'
        setFila(q => q.map((x, j) => (j === i ? { ...x, estado: 'erro', msg } : x)))
        if (e instanceof ApiError && e.status === 402) {
          toast(msg, 'erro')
          setFila(q => q.map((x, j) => (j > i ? { ...x, estado: 'erro', msg: 'Limite do plano atingido' } : x)))
          break
        }
      }
    }
    carregar(1); carregarStats(); recarregar()
  }

  const onDrop = (e: DragEvent<HTMLDivElement>) => {
    e.preventDefault(); setArrastando(false)
    if (!processando) enviar(Array.from(e.dataTransfer.files))
  }

  const exportarCSV = async () => {
    if (conta?.plano.id === 'gratuito') { toast('Exportação CSV está disponível a partir do plano Profissional.', 'erro'); return }
    setExportando(true)
    try {
      const todos: Documento[] = []
      for (let p = 1; p <= 50; p++) {
        const r = await api<DocumentoLista>(`/documents?${params(p, 100)}`)
        todos.push(...r.itens)
        if (todos.length >= r.total || r.itens.length === 0) break
      }
      const cab = ['Tipo', 'Área', 'Polo Ativo', 'Polo Passivo', 'Pedidos', 'Processo', 'Data do documento', 'Status', 'Revisado', 'Síntese', 'Arquivo', 'Enviado em']
      const rows = todos.map(d => [
        d.tipo, d.categoria_area, d.polo_ativo_ou_contratante.join('; '), d.polo_passivo_ou_contratado.join('; '),
        d.pedidos.join('; '), d.numero_processo_ou_id ?? '', dataBR(d.data_identificada), d.status_leitura,
        d.revisado ? 'Sim' : 'Não', d.sintese, d.nome_arquivo ?? '', dataBR(d.criado_em),
      ])
      const csv = [cab, ...rows].map(r => r.map(c => `"${String(c).replace(/"/g, '""')}"`).join(';')).join('\n')
      const url = URL.createObjectURL(new Blob(['﻿' + csv], { type: 'text/csv;charset=utf-8;' }))
      const a = document.createElement('a'); a.href = url
      a.download = `leitoradv_${new Date().toISOString().slice(0, 10)}.csv`; a.click(); URL.revokeObjectURL(url)
      toast(`${todos.length} registro(s) exportado(s).`)
    } catch (e) { toast(e instanceof Error ? e.message : 'Erro ao exportar', 'erro') }
    finally { setExportando(false) }
  }

  const atualizarDoc = (d: Documento) => {
    setDocs(xs => (aba === 'revisao' && d.revisado ? xs.filter(x => x.id !== d.id) : xs.map(x => (x.id === d.id ? d : x))))
    setSelecionado(d); if (ultimo?.id === d.id) setUltimo(d)
    carregarStats()
  }
  const removerDoc = (id: string) => {
    setDocs(xs => xs.filter(x => x.id !== id)); setTotal(t => t - 1)
    setSelecionado(null); if (ultimo?.id === id) setUltimo(null)
    carregarStats(); recarregar()
  }

  const limiteAtingido = !!conta && conta.uso.pecas_mes >= conta.uso.limite_pecas_mes
  const temFiltro = !!(busca || area || status)

  return (
    <>
      <PageHeader eyebrow={conta?.escritorio_nome ?? 'Leitor ADV'} titulo="Triagem de peças" />

      <div className="flex-1 px-4 sm:px-8 py-8 space-y-8">
        {/* Convites pendentes */}
        {conta?.convites.map(c => (
          <div key={c.id} className="glass px-5 py-4 flex flex-wrap items-center justify-between gap-3">
            <p className="text-[13px]" style={{ color: 'var(--text-1)' }}>Você foi convidado para a equipe <b>{c.escritorio_nome}</b>.</p>
            <Link href="/app/equipe"><Button size="sm">Ver convite</Button></Link>
          </div>
        ))}

        {/* KPIs */}
        <div className="grid grid-cols-2 lg:grid-cols-4 gap-4">
          <KpiCard label="Peças analisadas" value={stats?.total ?? 0} accent="blue" icon={<Ic d={ICON_DOC} />} />
          <KpiCard label="Taxa de leitura" value={stats?.taxa_leitura ?? 0} unit="%" accent="emerald" icon={<Ic d="M9 12l2 2 4-4m6 2a9 9 0 11-18 0 9 9 0 0118 0z" />} />
          <KpiCard label="Últimos 7 dias" value={stats?.ultimos_7_dias ?? 0} accent="gold" icon={<Ic d="M8 7V3m8 4V3m-9 8h10M5 21h14a2 2 0 002-2V7a2 2 0 00-2-2H5a2 2 0 00-2 2v12a2 2 0 002 2z" />} />
          <KpiCard label="Aguardando revisão" value={stats?.revisao_pendente ?? 0} accent="rose" icon={<Ic d="M12 9v2m0 4h.01M5.07 19h13.86c1.54 0 2.5-1.67 1.73-3L13.73 4c-.77-1.33-2.69-1.33-3.46 0L3.34 16c-.77 1.33.19 3 1.73 3z" />} />
        </div>

        {/* Upload + resultado */}
        <div className={`grid gap-6 ${ultimo ? 'lg:grid-cols-2' : 'max-w-2xl'}`}>
          <div className="glass rounded-[20px] p-6" style={{ border: `2px dashed ${arrastando ? 'var(--ink-primary)' : 'var(--border)'}` }}>
            <div className="flex items-center justify-between mb-4">
              <p className="text-sm font-semibold" style={{ color: 'var(--text-1)' }}>Enviar peças</p>
              {conta && <span className="text-[11px]" style={{ color: 'var(--text-3)' }}>{conta.uso.pecas_mes}/{conta.uso.limite_pecas_mes} no mês</span>}
            </div>
            {limiteAtingido ? (
              <div className="rounded-[16px] p-8 text-center space-y-3" style={{ background: 'var(--glass-bg)' }}>
                <p className="text-sm font-medium" style={{ color: 'var(--text-1)' }}>Limite mensal do plano {conta?.plano.nome} atingido</p>
                <p className="text-xs" style={{ color: 'var(--text-3)' }}>A cota renova no dia 1º. Para continuar agora, faça upgrade.</p>
                <Link href="/app/conta"><Button size="sm">Ver planos</Button></Link>
              </div>
            ) : (
              <div
                role="button" tabIndex={0}
                onClick={() => !processando && inputRef.current?.click()}
                onKeyDown={e => e.key === 'Enter' && !processando && inputRef.current?.click()}
                onDragOver={e => { e.preventDefault(); setArrastando(true) }}
                onDragLeave={() => setArrastando(false)}
                onDrop={onDrop}
                className="rounded-[16px] p-10 text-center cursor-pointer transition-all"
                style={{ background: arrastando ? 'oklch(0.68 0.14 230 / 0.06)' : 'var(--glass-bg)', opacity: processando ? 0.6 : 1 }}
              >
                <div className="flex flex-col items-center gap-3">
                  <div className="w-12 h-12 rounded-xl flex items-center justify-center" style={{ background: 'oklch(0.68 0.14 230 / 0.1)', color: 'var(--ink-primary)' }}>
                    {processando
                      ? <span className="w-5 h-5 border-2 border-t-transparent rounded-full" style={{ borderColor: 'var(--ink-primary)', animation: 'spin 0.8s linear infinite' }} />
                      : <Ic d="M7 16a4 4 0 01-.88-7.903A5 5 0 1115.9 6L16 6a5 5 0 011 9.9M15 13l-3-3m0 0l-3 3m3-3v12" />}
                  </div>
                  <p className="text-sm font-medium" style={{ color: 'var(--text-1)' }}>
                    {processando ? 'Processando...' : 'Arraste um ou vários PDFs, ou clique para selecionar'}
                  </p>
                  <p className="text-xs" style={{ color: 'var(--text-3)' }}>PDF digital ou escaneado · até 20 MB e 150 páginas cada</p>
                </div>
              </div>
            )}
            <input ref={inputRef} type="file" accept="application/pdf" multiple className="hidden"
              onChange={e => { enviar(Array.from(e.target.files ?? [])); e.target.value = '' }} />

            {fila.length > 0 && (
              <ul className="mt-4 space-y-1.5">
                {fila.map((f, i) => (
                  <li key={i} className="flex items-center justify-between gap-3 text-[12px] px-3 py-2 rounded-xl" style={{ background: 'var(--glass-bg)' }}>
                    <span className="truncate" style={{ color: 'var(--text-2)' }}>{f.nome}</span>
                    <span className="shrink-0" style={{ color: f.estado === 'ok' ? 'var(--emerald)' : f.estado === 'erro' ? 'var(--rose)' : 'var(--text-3)' }} title={f.msg}>
                      {f.estado === 'ok' ? 'Concluído' : f.estado === 'erro' ? (f.msg ?? 'Erro') : f.estado === 'processando' ? 'Lendo...' : 'Na fila'}
                    </span>
                  </li>
                ))}
              </ul>
            )}
          </div>

          {ultimo && (
            <div className="glass rounded-[20px] p-6 space-y-4" style={{ animation: 'fade-up 0.4s cubic-bezier(0.22,1,0.36,1) forwards' }}>
              <div className="flex items-start justify-between gap-3">
                <p className="text-sm font-semibold" style={{ color: 'var(--text-1)' }}>Última extração</p>
                <StatusBadge doc={ultimo} />
              </div>
              <div>
                <p className="eyebrow mb-1">Tipo</p>
                <p className="text-sm font-medium" style={{ color: 'var(--text-1)' }}>{ultimo.tipo}</p>
              </div>
              <div className="flex flex-wrap gap-4">
                <Badge status={AREA_COR[ultimo.categoria_area] ?? 'ativo'} label={ultimo.categoria_area} />
                {ultimo.numero_processo_ou_id && <span className="text-xs font-mono" style={{ color: 'var(--text-2)' }}>{ultimo.numero_processo_ou_id}</span>}
              </div>
              <p className="text-[13px] leading-relaxed" style={{ color: 'var(--text-2)' }}>{ultimo.motivo_falha ?? ultimo.sintese}</p>
              <Button size="sm" variant="ghost" onClick={() => setSelecionado(ultimo)}>
                {ultimo.status_leitura === 'Falha' ? 'Revisar agora' : 'Ver detalhes'}
              </Button>
            </div>
          )}
        </div>

        {/* Histórico */}
        <div id="historico" className="glass rounded-[20px] overflow-hidden">
          <div className="px-4 sm:px-6 py-4 space-y-3" style={{ borderBottom: '1px solid var(--border)' }}>
            <div className="flex flex-wrap items-center justify-between gap-3">
              <div className="flex gap-1 p-1 rounded-[14px]" style={{ background: 'var(--glass-bg)', border: '1px solid var(--border)' }}>
                {([['todas', 'Histórico'], ['revisao', `Fila de revisão${stats?.revisao_pendente ? ` (${stats.revisao_pendente})` : ''}`]] as const).map(([id, label]) => (
                  <button key={id} onClick={() => setAba(id)} className="px-3 py-1.5 rounded-[10px] text-[12px] font-medium transition-all"
                    style={{ background: aba === id ? 'var(--ink-primary)' : 'transparent', color: aba === id ? '#050d1a' : 'var(--text-2)' }}>
                    {label}
                  </button>
                ))}
              </div>
              <Button variant="ghost" size="sm" onClick={exportarCSV} loading={exportando}>Exportar CSV</Button>
            </div>

            <div className="flex flex-col sm:flex-row gap-2">
              <input type="search" value={busca} onChange={e => setBusca(e.target.value)}
                placeholder="Buscar por parte, processo, tipo, pedido..."
                className="flex-1 px-4 py-2 text-[13px] rounded-[12px] outline-none"
                style={{ background: 'var(--glass-bg)', border: '1px solid var(--border)', color: 'var(--text-1)' }} />
              <select value={area} onChange={e => setArea(e.target.value)} className="px-3 py-2 text-[13px] rounded-[12px] outline-none"
                style={{ background: 'var(--glass-bg)', border: '1px solid var(--border)', color: 'var(--text-1)' }}>
                <option value="" style={{ background: '#08132a' }}>Todas as áreas</option>
                {AREAS.map(a => <option key={a} value={a} style={{ background: '#08132a' }}>{a}{stats?.por_area[a] ? ` (${stats.por_area[a]})` : ''}</option>)}
              </select>
              {aba === 'todas' && (
                <select value={status} onChange={e => setStatus(e.target.value)} className="px-3 py-2 text-[13px] rounded-[12px] outline-none"
                  style={{ background: 'var(--glass-bg)', border: '1px solid var(--border)', color: 'var(--text-1)' }}>
                  <option value="" style={{ background: '#08132a' }}>Todos os status</option>
                  <option value="Sucesso" style={{ background: '#08132a' }}>Sucesso</option>
                  <option value="Falha" style={{ background: '#08132a' }}>Falha</option>
                </select>
              )}
              {temFiltro && <Button size="sm" variant="ghost" onClick={() => { setBusca(''); setArea(''); setStatus('') }}>Limpar</Button>}
            </div>
            <p className="text-[11px]" style={{ color: 'var(--text-3)' }}>
              {total} registro(s){conta?.plano.historico_dias ? ` · plano ${conta.plano.nome} mostra os últimos ${conta.plano.historico_dias} dias` : ''}
            </p>
          </div>

          {!carregando && docs.length === 0 ? (
            <EmptyState icon={<Ic d={ICON_DOC} />}
              title={aba === 'revisao' ? 'Nada para revisar' : temFiltro ? 'Nenhum resultado' : 'Nenhuma peça processada'}
              description={aba === 'revisao' ? 'Peças que a IA não conseguir ler aparecem aqui para conferência humana.' : temFiltro ? 'Ajuste a busca ou os filtros.' : 'Envie um PDF para iniciar a extração automática.'} />
          ) : (
            <>
              {/* tabela no desktop */}
              <div className="hidden md:block overflow-x-auto">
                <table className="w-full text-[13px]">
                  <thead>
                    <tr style={{ borderBottom: '1px solid var(--border)' }}>
                      {['Tipo / Processo', 'Área', 'Partes', 'Enviado', 'Status'].map(h => (
                        <th key={h} className="text-left px-6 py-3" style={{ color: 'var(--text-3)', fontSize: 11, letterSpacing: '0.06em', textTransform: 'uppercase', fontWeight: 500 }}>{h}</th>
                      ))}
                    </tr>
                  </thead>
                  <tbody>
                    {docs.map(d => (
                      <tr key={d.id} onClick={() => setSelecionado(d)} className="cursor-pointer transition-colors hover:bg-white/[0.03]" style={{ borderBottom: '1px solid var(--border)' }}>
                        <td className="px-6 py-4">
                          <p className="font-medium truncate max-w-[240px]" style={{ color: 'var(--text-1)' }}>{d.tipo}</p>
                          <p className="text-[11px] font-mono mt-0.5 truncate max-w-[240px]" style={{ color: 'var(--text-3)' }}>{d.numero_processo_ou_id ?? d.nome_arquivo ?? ''}</p>
                        </td>
                        <td className="px-6 py-4"><Badge status={AREA_COR[d.categoria_area] ?? 'ativo'} label={d.categoria_area} /></td>
                        <td className="px-6 py-4"><p className="truncate max-w-[220px]" style={{ color: 'var(--text-2)' }}>{[...d.polo_ativo_ou_contratante, ...d.polo_passivo_ou_contratado].join(', ') || '—'}</p></td>
                        <td className="px-6 py-4" style={{ color: 'var(--text-3)' }}>{dataBR(d.criado_em)}</td>
                        <td className="px-6 py-4"><StatusBadge doc={d} /></td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
              {/* cartões no celular */}
              <ul className="md:hidden">
                {docs.map(d => (
                  <li key={d.id} onClick={() => setSelecionado(d)} className="px-4 py-4 space-y-2 cursor-pointer" style={{ borderBottom: '1px solid var(--border)' }}>
                    <div className="flex items-start justify-between gap-3">
                      <p className="text-[13px] font-medium" style={{ color: 'var(--text-1)' }}>{d.tipo}</p>
                      <StatusBadge doc={d} />
                    </div>
                    <p className="text-[12px] truncate" style={{ color: 'var(--text-2)' }}>{[...d.polo_ativo_ou_contratante, ...d.polo_passivo_ou_contratado].join(', ') || '—'}</p>
                    <p className="text-[11px]" style={{ color: 'var(--text-3)' }}>{d.categoria_area} · {dataBR(d.criado_em)}</p>
                  </li>
                ))}
              </ul>
              {docs.length < total && (
                <div className="p-4 text-center">
                  <Button variant="ghost" size="sm" loading={carregando} onClick={() => carregar(pagina + 1)}>Carregar mais</Button>
                </div>
              )}
            </>
          )}
        </div>
      </div>

      <Modal open={!!selecionado} onClose={() => setSelecionado(null)} title="Detalhes da peça">
        {selecionado && <DocumentoDetalhe key={selecionado.id + String(selecionado.revisado)} doc={selecionado} onAtualizado={atualizarDoc} onExcluido={removerDoc} />}
      </Modal>
    </>
  )
}
