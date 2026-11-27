'use client'

import { useEffect, useState } from 'react'
import { useRouter, useSearchParams } from 'next/navigation'
import { Suspense } from 'react'
import { api } from '@/lib/api'
import { supabase } from '@/lib/supabase'
import { PLANOS, brl } from '@/lib/plans'
import { useConta } from '@/lib/useConta'
import { useToast } from '@/components/ui/Toast'
import PageHeader from '@/components/PageHeader'
import Button from '@/components/ui/Button'

function Conteudo() {
  const { conta, recarregar } = useConta()
  const toast = useToast()
  const router = useRouter()
  const qs = useSearchParams()
  const [carregando, setCarregando] = useState('')
  const [confirmar, setConfirmar] = useState('')
  const dono = conta?.papel === 'dono'

  useEffect(() => {
    const s = qs.get('assinatura')
    if (s === 'ok') { toast('Assinatura confirmada! O plano é ativado em alguns segundos.'); setTimeout(recarregar, 3000) }
    if (s === 'cancelada') toast('Pagamento não concluído. Nada foi cobrado.', 'erro')
  }, [qs, toast, recarregar])

  if (!conta) return null
  const pct = Math.min(100, Math.round((conta.uso.pecas_mes / Math.max(1, conta.uso.limite_pecas_mes)) * 100))

  const assinar = async (plano: string) => {
    setCarregando(plano)
    try {
      const { url } = await api<{ url: string }>('/billing/checkout', { method: 'POST', body: JSON.stringify({ plano }) })
      window.location.href = url
    } catch (e) { toast(e instanceof Error ? e.message : 'Erro', 'erro'); setCarregando('') }
  }
  const portal = async () => {
    setCarregando('portal')
    try { const { url } = await api<{ url: string }>('/billing/portal', { method: 'POST' }); window.location.href = url }
    catch (e) { toast(e instanceof Error ? e.message : 'Erro', 'erro'); setCarregando('') }
  }
  const excluirConta = async () => {
    try {
      await api('/me', { method: 'DELETE' })
      await supabase.auth.signOut()
      router.replace('/?conta=excluida')
    } catch (e) { toast(e instanceof Error ? e.message : 'Erro', 'erro') }
  }

  return (
    <>
      <PageHeader eyebrow="Conta" titulo="Plano e assinatura" />
      <div className="flex-1 px-4 sm:px-8 py-8 space-y-8 max-w-5xl">
        <div className="glass p-6 grid sm:grid-cols-3 gap-6">
          <div>
            <p className="eyebrow mb-1">Plano atual</p>
            <p className="text-2xl font-bold" style={{ color: 'var(--text-1)' }}>{conta.plano.nome}</p>
            <p className="text-[12px] mt-1" style={{ color: 'var(--text-3)' }}>{conta.escritorio_nome}</p>
          </div>
          <div>
            <p className="eyebrow mb-2">Peças neste mês</p>
            <p className="text-sm mb-2" style={{ color: 'var(--text-1)' }}>{conta.uso.pecas_mes} de {conta.uso.limite_pecas_mes}</p>
            <div className="h-1.5 rounded-full overflow-hidden" style={{ background: 'var(--border)' }}>
              <div className="h-full" style={{ width: `${pct}%`, background: pct >= 90 ? 'var(--rose)' : 'var(--ink-primary)' }} />
            </div>
          </div>
          <div>
            <p className="eyebrow mb-2">Operadores</p>
            <p className="text-sm" style={{ color: 'var(--text-1)' }}>{conta.uso.operadores} de {conta.uso.limite_operadores}</p>
            {dono && conta.assinatura_ativa && (
              <Button className="mt-3" size="sm" variant="ghost" loading={carregando === 'portal'} onClick={portal}>Gerenciar assinatura e notas</Button>
            )}
          </div>
        </div>

        <div>
          <p className="text-sm font-semibold mb-4" style={{ color: 'var(--text-1)' }}>Planos</p>
          <div className="grid md:grid-cols-3 gap-4">
            {PLANOS.map(p => {
              const atual = p.id === conta.plano.id
              return (
                <div key={p.id} className="glass p-6 flex flex-col gap-4" style={p.destaque ? { borderColor: 'oklch(0.78 0.13 85 / 0.4)' } : undefined}>
                  <div>
                    <p className="text-xs font-medium mb-1" style={{ color: p.destaque ? 'var(--ink-gold)' : 'var(--text-3)' }}>{p.nome.toUpperCase()}</p>
                    <p className="text-2xl font-bold" style={{ color: 'var(--text-1)' }}>
                      {brl(p.preco)}{p.preco > 0 && <span className="text-xs font-normal" style={{ color: 'var(--text-3)' }}>/mês</span>}
                    </p>
                  </div>
                  <ul className="space-y-1.5 flex-1">
                    {p.itens.map(i => <li key={i} className="text-[12px]" style={{ color: 'var(--text-2)' }}>✓ {i}</li>)}
                  </ul>
                  {atual ? <Button size="sm" variant="ghost" disabled>Plano atual</Button>
                    : p.preco === 0 ? (conta.assinatura_ativa && dono ? <Button size="sm" variant="ghost" onClick={portal}>Cancelar assinatura</Button> : null)
                    : dono ? (conta.assinatura_ativa
                      ? <Button size="sm" variant="ghost" onClick={portal}>Trocar de plano</Button>
                      : <Button size="sm" loading={carregando === p.id} onClick={() => assinar(p.id)}>{conta.stripe_disponivel ? 'Assinar' : 'Falar com vendas'}</Button>)
                    : <p className="text-[11px]" style={{ color: 'var(--text-3)' }}>Peça ao responsável pelo escritório.</p>}
                </div>
              )
            })}
          </div>
          <p className="text-[11px] mt-3" style={{ color: 'var(--text-3)' }}>Pagamento por cartão via Stripe. Cancele quando quiser; o acesso pago vale até o fim do período.</p>
        </div>

        <div className="glass p-6 space-y-3" style={{ borderColor: 'oklch(0.68 0.14 20 / 0.25)' }}>
          <p className="text-sm font-semibold" style={{ color: 'var(--text-1)' }}>Excluir conta (LGPD)</p>
          <p className="text-[12px]" style={{ color: 'var(--text-2)' }}>
            {dono
              ? 'Apaga definitivamente o escritório, todas as peças analisadas e os PDFs armazenados. Não há como desfazer.'
              : 'Remove seu acesso. As peças que você enviou continuam com o escritório.'}
          </p>
          <div className="flex flex-col sm:flex-row gap-3 sm:items-end">
            <label className="flex-1">
              <span className="eyebrow mb-1 block">Digite EXCLUIR para confirmar</span>
              <input className="input-field" value={confirmar} onChange={e => setConfirmar(e.target.value)} />
            </label>
            <Button size="sm" variant="destructive" disabled={confirmar !== 'EXCLUIR'} onClick={excluirConta}>Excluir definitivamente</Button>
          </div>
        </div>
      </div>
    </>
  )
}

export default function ContaPage() {
  return <Suspense><Conteudo /></Suspense>
}
