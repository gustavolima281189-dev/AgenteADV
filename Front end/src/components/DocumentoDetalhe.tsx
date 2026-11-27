'use client'

import { useState } from 'react'
import { api, AREAS, dataBR, Documento } from '@/lib/api'
import { useConta } from '@/lib/useConta'
import { useToast } from '@/components/ui/Toast'
import Badge from '@/components/ui/Badge'
import Button from '@/components/ui/Button'

export const AREA_COR: Record<string, string> = {
  'Cível': 'ativo', 'Trabalhista': 'pendente', 'Tributário': 'pendente', 'Criminal': 'atrasado',
  'Contratual': 'ativo', 'Administrativo': 'concluido', 'Previdenciário': 'pendente',
  'Família': 'ativo', 'Consumidor': 'concluido', 'Outros': 'concluido',
}

export function StatusBadge({ doc }: { doc: Documento }) {
  if (doc.status_leitura === 'Falha' && !doc.revisado) return <Badge status="atrasado" label="Revisar" />
  if (doc.revisado) return <Badge status="concluido" label="Revisado" />
  return <Badge status="sucesso" />
}

interface Props {
  doc: Documento
  onAtualizado: (d: Documento) => void
  onExcluido: (id: string) => void
}

const linhas = (s: string) => s.split('\n').map(x => x.trim()).filter(Boolean)

export default function DocumentoDetalhe({ doc, onAtualizado, onExcluido }: Props) {
  const { conta } = useConta()
  const toast = useToast()
  const [editando, setEditando] = useState(doc.status_leitura === 'Falha' && !doc.revisado)
  const [salvando, setSalvando] = useState(false)
  const [confirmarExclusao, setConfirmarExclusao] = useState(false)
  const [f, setF] = useState({
    tipo: doc.tipo,
    categoria_area: doc.categoria_area,
    numero_processo_ou_id: doc.numero_processo_ou_id ?? '',
    data_identificada: doc.data_identificada ?? '',
    polo_ativo: doc.polo_ativo_ou_contratante.join('\n'),
    polo_passivo: doc.polo_passivo_ou_contratado.join('\n'),
    pedidos: doc.pedidos.join('\n'),
    sintese: doc.sintese,
  })
  const podeExcluir = conta?.papel === 'dono' || doc.user_id === conta?.user_id

  const salvar = async (marcarRevisado: boolean) => {
    setSalvando(true)
    try {
      const d = await api<Documento>(`/documents/${doc.id}`, {
        method: 'PATCH',
        body: JSON.stringify({
          tipo: f.tipo, categoria_area: f.categoria_area,
          numero_processo_ou_id: f.numero_processo_ou_id || null,
          data_identificada: f.data_identificada || null,
          polo_ativo_ou_contratante: linhas(f.polo_ativo),
          polo_passivo_ou_contratado: linhas(f.polo_passivo),
          pedidos: linhas(f.pedidos),
          sintese: f.sintese,
          ...(marcarRevisado ? { revisado: true } : {}),
        }),
      })
      onAtualizado(d); setEditando(false)
      toast(marcarRevisado ? 'Peça revisada e retirada da fila.' : 'Alterações salvas.')
    } catch (e) { toast(e instanceof Error ? e.message : 'Erro ao salvar', 'erro') }
    finally { setSalvando(false) }
  }

  const marcarRevisado = async () => {
    try {
      const d = await api<Documento>(`/documents/${doc.id}`, { method: 'PATCH', body: JSON.stringify({ revisado: true }) })
      onAtualizado(d); toast('Marcada como revisada.')
    } catch (e) { toast(e instanceof Error ? e.message : 'Erro', 'erro') }
  }

  const baixar = async () => {
    try {
      const { url } = await api<{ url: string }>(`/documents/${doc.id}/arquivo`)
      window.open(url, '_blank', 'noopener')
    } catch (e) { toast(e instanceof Error ? e.message : 'Erro ao baixar', 'erro') }
  }

  const excluir = async () => {
    try {
      await api(`/documents/${doc.id}`, { method: 'DELETE' })
      onExcluido(doc.id); toast('Peça e arquivo excluídos definitivamente.')
    } catch (e) { toast(e instanceof Error ? e.message : 'Erro ao excluir', 'erro') }
  }

  return (
    <div className="space-y-5">
      <div className="flex gap-2 flex-wrap items-center">
        <StatusBadge doc={doc} />
        <Badge status={AREA_COR[doc.categoria_area] ?? 'ativo'} label={doc.categoria_area} />
        {doc.texto_truncado && <Badge status="pendente" label="Peça longa: trecho central resumido" />}
        {doc.nome_arquivo && <span className="text-[11px] truncate" style={{ color: 'var(--text-3)' }}>{doc.nome_arquivo}{doc.paginas ? ` · ${doc.paginas} pág.` : ''}</span>}
      </div>

      {doc.motivo_falha && !doc.revisado && (
        <p className="text-[12px] px-3 py-2 rounded-xl" style={{ background: 'oklch(0.68 0.14 20 / 0.1)', color: 'var(--rose)', border: '1px solid oklch(0.68 0.14 20 / 0.25)' }}>
          {doc.motivo_falha} Confira o PDF original e corrija os campos abaixo.
        </p>
      )}

      {editando ? (
        <div className="space-y-4">
          <Campo label="Tipo"><input className="input-field" value={f.tipo} onChange={e => setF({ ...f, tipo: e.target.value })} /></Campo>
          <div className="grid sm:grid-cols-3 gap-4">
            <Campo label="Área">
              <select className="input-field" value={f.categoria_area} onChange={e => setF({ ...f, categoria_area: e.target.value })}>
                {AREAS.map(a => <option key={a} value={a} style={{ background: '#08132a' }}>{a}</option>)}
              </select>
            </Campo>
            <Campo label="Processo / ID"><input className="input-field font-mono" value={f.numero_processo_ou_id} onChange={e => setF({ ...f, numero_processo_ou_id: e.target.value })} /></Campo>
            <Campo label="Data"><input type="date" className="input-field" value={f.data_identificada} onChange={e => setF({ ...f, data_identificada: e.target.value })} /></Campo>
          </div>
          <div className="grid sm:grid-cols-2 gap-4">
            <Campo label="Polo ativo (um por linha)"><textarea rows={3} className="input-field" value={f.polo_ativo} onChange={e => setF({ ...f, polo_ativo: e.target.value })} /></Campo>
            <Campo label="Polo passivo (um por linha)"><textarea rows={3} className="input-field" value={f.polo_passivo} onChange={e => setF({ ...f, polo_passivo: e.target.value })} /></Campo>
          </div>
          <Campo label="Pedidos (um por linha)"><textarea rows={3} className="input-field" value={f.pedidos} onChange={e => setF({ ...f, pedidos: e.target.value })} /></Campo>
          <Campo label="Síntese"><textarea rows={3} className="input-field" value={f.sintese} onChange={e => setF({ ...f, sintese: e.target.value })} /></Campo>
        </div>
      ) : (
        <div className="space-y-5">
          <Info label="Tipo" valor={doc.tipo} />
          <div className="grid grid-cols-2 gap-4">
            <Info label="Processo / ID" valor={doc.numero_processo_ou_id ?? '—'} mono />
            <Info label="Data identificada" valor={dataBR(doc.data_identificada)} />
          </div>
          <div className="grid sm:grid-cols-2 gap-4">
            <Lista label="Polo ativo" itens={doc.polo_ativo_ou_contratante} cor="oklch(0.68 0.14 230 / 0.08)" />
            <Lista label="Polo passivo" itens={doc.polo_passivo_ou_contratado} cor="oklch(0.78 0.13 85 / 0.08)" />
          </div>
          {doc.pedidos.length > 0 && <Lista label="Pedidos" itens={doc.pedidos} cor="var(--glass-bg)" />}
          <div>
            <p className="eyebrow mb-2">Síntese</p>
            <p className="text-[13px] leading-relaxed px-3 py-2.5 rounded-xl" style={{ background: 'var(--glass-bg)', color: 'var(--text-1)', border: '1px solid var(--border)' }}>{doc.sintese || '—'}</p>
          </div>
        </div>
      )}

      <div className="flex flex-wrap gap-2 pt-2" style={{ borderTop: '1px solid var(--border)', paddingTop: 16 }}>
        {editando ? (
          <>
            <Button size="sm" loading={salvando} onClick={() => salvar(true)}>Salvar e marcar revisado</Button>
            <Button size="sm" variant="ghost" disabled={salvando} onClick={() => salvar(false)}>Só salvar</Button>
            <Button size="sm" variant="ghost" onClick={() => setEditando(false)}>Cancelar</Button>
            {doc.tem_arquivo && <Button size="sm" variant="ghost" onClick={baixar}>Abrir PDF original</Button>}
          </>
        ) : (
          <>
            <Button size="sm" variant="ghost" onClick={() => setEditando(true)}>Corrigir dados</Button>
            {doc.status_leitura === 'Falha' && !doc.revisado && <Button size="sm" onClick={marcarRevisado}>Marcar revisado</Button>}
            {doc.tem_arquivo && <Button size="sm" variant="ghost" onClick={baixar}>Baixar PDF original</Button>}
          </>
        )}
        <span className="flex-1" />
        {podeExcluir && (confirmarExclusao ? (
          <>
            <Button size="sm" variant="destructive" onClick={excluir}>Confirmar exclusão definitiva</Button>
            <Button size="sm" variant="ghost" onClick={() => setConfirmarExclusao(false)}>Não</Button>
          </>
        ) : (
          <Button size="sm" variant="destructive" onClick={() => setConfirmarExclusao(true)}>Excluir</Button>
        ))}
      </div>
    </div>
  )
}

function Campo({ label, children }: { label: string; children: React.ReactNode }) {
  return <label className="block"><span className="eyebrow mb-1 block">{label}</span>{children}</label>
}

function Info({ label, valor, mono = false }: { label: string; valor: string; mono?: boolean }) {
  return (
    <div className="min-w-0">
      <p className="eyebrow mb-1">{label}</p>
      <p className={`text-sm font-medium break-words ${mono ? 'font-mono' : ''}`} style={{ color: 'var(--text-1)' }}>{valor}</p>
    </div>
  )
}

function Lista({ label, itens, cor }: { label: string; itens: string[]; cor: string }) {
  return (
    <div>
      <p className="eyebrow mb-2">{label}</p>
      {itens.length > 0
        ? itens.map((p, i) => <p key={i} className="text-xs px-2.5 py-1.5 rounded-xl mb-1" style={{ background: cor, color: 'var(--text-1)' }}>{p}</p>)
        : <p className="text-xs italic" style={{ color: 'var(--text-3)' }}>Não identificado</p>}
    </div>
  )
}
