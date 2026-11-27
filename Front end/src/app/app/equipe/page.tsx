'use client'

import { useCallback, useEffect, useState } from 'react'
import Link from 'next/link'
import { api, Equipe } from '@/lib/api'
import { useConta } from '@/lib/useConta'
import { useToast } from '@/components/ui/Toast'
import PageHeader from '@/components/PageHeader'
import Button from '@/components/ui/Button'
import Badge from '@/components/ui/Badge'

export default function EquipePage() {
  const { conta, recarregar } = useConta()
  const toast = useToast()
  const [equipe, setEquipe] = useState<Equipe | null>(null)
  const [email, setEmail] = useState('')
  const [enviando, setEnviando] = useState(false)
  const [nome, setNome] = useState('')
  const dono = conta?.papel === 'dono'

  const carregar = useCallback(async () => {
    try { const e = await api<Equipe>('/team'); setEquipe(e); setNome(e.escritorio_nome) }
    catch (e) { toast(e instanceof Error ? e.message : 'Erro', 'erro') }
  }, [toast])
  useEffect(() => { carregar() }, [carregar])

  const convidar = async (ev: React.FormEvent) => {
    ev.preventDefault(); setEnviando(true)
    try {
      await api('/team/invite', { method: 'POST', body: JSON.stringify({ email }) })
      toast(`Convite criado. Peça para ${email} criar a conta com este mesmo e-mail.`)
      setEmail(''); carregar(); recarregar()
    } catch (e) { toast(e instanceof Error ? e.message : 'Erro', 'erro') }
    finally { setEnviando(false) }
  }

  const remover = async (id: string, mail: string) => {
    if (!confirm(`Remover ${mail} da equipe? As peças enviadas por essa pessoa continuam no escritório.`)) return
    try { await api(`/team/${id}`, { method: 'DELETE' }); toast('Membro removido.'); carregar(); recarregar() }
    catch (e) { toast(e instanceof Error ? e.message : 'Erro', 'erro') }
  }

  const renomear = async () => {
    try { await api('/me/escritorio', { method: 'PATCH', body: JSON.stringify({ nome }) }); toast('Nome atualizado.'); recarregar() }
    catch (e) { toast(e instanceof Error ? e.message : 'Erro', 'erro') }
  }

  const aceitar = async (id: string, nomeEsc: string) => {
    if (!confirm(`Entrar na equipe ${nomeEsc}? Você deixará o espaço atual e as peças dele ficarão lá.`)) return
    try { await api(`/team/accept/${id}`, { method: 'POST' }); toast(`Bem-vindo à equipe ${nomeEsc}.`); await recarregar(); carregar() }
    catch (e) { toast(e instanceof Error ? e.message : 'Erro', 'erro') }
  }

  const cheio = !!equipe && equipe.membros.length >= equipe.limite_operadores

  return (
    <>
      <PageHeader eyebrow="Escritório" titulo="Equipe" />
      <div className="flex-1 px-4 sm:px-8 py-8 space-y-6 max-w-3xl">
        {conta?.convites.map(c => (
          <div key={c.id} className="glass p-5 flex flex-wrap items-center justify-between gap-3">
            <p className="text-[13px]" style={{ color: 'var(--text-1)' }}>Convite para a equipe <b>{c.escritorio_nome}</b></p>
            <Button size="sm" onClick={() => aceitar(c.id, c.escritorio_nome)}>Aceitar convite</Button>
          </div>
        ))}

        {dono && (
          <div className="glass p-6 space-y-3">
            <p className="text-sm font-semibold" style={{ color: 'var(--text-1)' }}>Nome do escritório</p>
            <div className="flex gap-3 items-end">
              <input className="input-field flex-1" value={nome} onChange={e => setNome(e.target.value)} maxLength={120} />
              <Button size="sm" variant="ghost" onClick={renomear} disabled={nome.trim().length < 2}>Salvar</Button>
            </div>
          </div>
        )}

        <div className="glass overflow-hidden">
          <div className="px-6 py-4 flex items-center justify-between" style={{ borderBottom: '1px solid var(--border)' }}>
            <p className="text-sm font-semibold" style={{ color: 'var(--text-1)' }}>Operadores</p>
            {equipe && <span className="text-[11px]" style={{ color: 'var(--text-3)' }}>{equipe.membros.length} de {equipe.limite_operadores}</span>}
          </div>
          <ul>
            {equipe?.membros.map(m => (
              <li key={m.id} className="px-6 py-3.5 flex items-center justify-between gap-3" style={{ borderBottom: '1px solid var(--border)' }}>
                <div className="min-w-0">
                  <p className="text-[13px] truncate" style={{ color: 'var(--text-1)' }}>{m.email}</p>
                  <div className="flex gap-2 mt-1">
                    <Badge status={m.papel === 'dono' ? 'pendente' : 'ativo'} label={m.papel === 'dono' ? 'Responsável' : 'Operador'} />
                    {m.status === 'convidado' && <Badge status="concluido" label="Convite pendente" />}
                  </div>
                </div>
                {dono && m.papel !== 'dono' && <Button size="sm" variant="destructive" onClick={() => remover(m.id, m.email)}>Remover</Button>}
              </li>
            ))}
          </ul>
          {dono && (
            <div className="p-6">
              {cheio ? (
                <div className="flex flex-wrap items-center justify-between gap-3">
                  <p className="text-[13px]" style={{ color: 'var(--text-2)' }}>
                    O plano {conta?.plano.nome} permite {equipe?.limite_operadores} operador(es).
                  </p>
                  <Link href="/app/conta"><Button size="sm">Fazer upgrade</Button></Link>
                </div>
              ) : (
                <form onSubmit={convidar} className="flex flex-col sm:flex-row gap-3 sm:items-end">
                  <label className="flex-1">
                    <span className="eyebrow mb-1 block">Convidar por e-mail</span>
                    <input type="email" required className="input-field" placeholder="colega@escritorio.com.br" value={email} onChange={e => setEmail(e.target.value)} />
                  </label>
                  <Button type="submit" size="sm" loading={enviando}>Convidar</Button>
                </form>
              )}
              <p className="text-[11px] mt-3" style={{ color: 'var(--text-3)' }}>
                A pessoa convidada cria a conta em <b>/cadastro</b> com o mesmo e-mail e entra direto na equipe. Todos veem o histórico do escritório.
              </p>
            </div>
          )}
        </div>
      </div>
    </>
  )
}
