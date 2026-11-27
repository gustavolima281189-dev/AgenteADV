'use client'

import { useState } from 'react'
import { usePathname } from 'next/navigation'
import Link from 'next/link'
import { useConta } from '@/lib/useConta'

const ICON = {
  analisar: 'M9 12h6m-6 4h6m2 5H7a2 2 0 01-2-2V5a2 2 0 012-2h5.586a1 1 0 01.707.293l5.414 5.414a1 1 0 01.293.707V19a2 2 0 01-2 2z',
  equipe: 'M17 20h5v-2a3 3 0 00-5.356-1.857M17 20H7m10 0v-2c0-.656-.126-1.283-.356-1.857M7 20H2v-2a3 3 0 015.356-1.857M7 20v-2c0-.656.126-1.283.356-1.857m0 0a5.002 5.002 0 019.288 0M15 7a3 3 0 11-6 0 3 3 0 016 0z',
  conta: 'M10.325 4.317c.426-1.756 2.924-1.756 3.35 0a1.724 1.724 0 002.573 1.066c1.543-.94 3.31.826 2.37 2.37a1.724 1.724 0 001.065 2.572c1.756.426 1.756 2.924 0 3.35a1.724 1.724 0 00-1.066 2.573c.94 1.543-.826 3.31-2.37 2.37a1.724 1.724 0 00-2.572 1.065c-.426 1.756-2.924 1.756-3.35 0a1.724 1.724 0 00-2.573-1.066c-1.543.94-3.31-.826-2.37-2.37a1.724 1.724 0 00-1.065-2.572c-1.756-.426-1.756-2.924 0-3.35a1.724 1.724 0 001.066-2.573c-.94-1.543.826-3.31 2.37-2.37.996.608 2.296.07 2.572-1.065zM15 12a3 3 0 11-6 0 3 3 0 016 0z',
  sair: 'M17 16l4-4m0 0l-4-4m4 4H7m6 4v1a3 3 0 01-3 3H6a3 3 0 01-3-3V7a3 3 0 013-3h4a3 3 0 013 3v1',
}

const Icone = ({ d }: { d: string }) => (
  <svg className="w-4 h-4" fill="none" viewBox="0 0 24 24" stroke="currentColor" strokeWidth={1.5}>
    <path strokeLinecap="round" strokeLinejoin="round" d={d} />
  </svg>
)

const NAV = [
  { href: '/app', label: 'Peças', icon: ICON.analisar },
  { href: '/app/equipe', label: 'Equipe', icon: ICON.equipe },
  { href: '/app/conta', label: 'Conta e plano', icon: ICON.conta },
]

export default function AppSidebar() {
  const pathname = usePathname()
  const { conta, sair } = useConta()
  const [aberto, setAberto] = useState(false)
  if (!conta) return null
  const pct = Math.min(100, Math.round((conta.uso.pecas_mes / Math.max(1, conta.uso.limite_pecas_mes)) * 100))

  return (
    <>
      {/* Barra superior no celular */}
      <div className="lg:hidden fixed top-0 inset-x-0 z-30 flex items-center justify-between px-4 h-14"
        style={{ background: 'rgba(5,13,26,0.9)', backdropFilter: 'blur(16px)', borderBottom: '1px solid var(--border)' }}>
        <span className="text-sm font-bold" style={{ color: 'var(--text-1)' }}>Leitor ADV</span>
        <button aria-label="Abrir menu" onClick={() => setAberto(true)} className="w-9 h-9 flex items-center justify-center rounded-lg"
          style={{ border: '1px solid var(--border)', color: 'var(--text-1)' }}>
          <Icone d="M4 6h16M4 12h16M4 18h16" />
        </button>
      </div>
      {aberto && <div className="lg:hidden fixed inset-0 z-30" style={{ background: 'rgba(0,0,0,0.5)' }} onClick={() => setAberto(false)} />}

      <aside
        className={`fixed inset-y-0 left-0 flex flex-col z-40 transition-transform duration-300 lg:translate-x-0 ${aberto ? 'translate-x-0' : '-translate-x-full'}`}
        style={{ width: 232, background: 'rgba(5,13,26,0.96)', backdropFilter: 'blur(20px)', borderRight: '1px solid var(--border)' }}
      >
        <div className="px-5 pt-7 pb-6" style={{ borderBottom: '1px solid var(--border)' }}>
          <div className="flex items-center gap-2.5">
            <div className="w-7 h-7 rounded-lg flex items-center justify-center" style={{ background: 'var(--ink-primary)', color: '#050d1a' }}>
              <svg className="w-4 h-4" fill="currentColor" viewBox="0 0 24 24"><path d={ICON.analisar} /></svg>
            </div>
            <div className="min-w-0">
              <p className="text-xs leading-none" style={{ color: 'var(--text-1)', fontWeight: 700 }}>Leitor ADV</p>
              <p className="text-[10px] mt-1 truncate" style={{ color: 'var(--text-3)' }}>{conta.escritorio_nome}</p>
            </div>
          </div>
        </div>

        <nav className="flex-1 px-3 py-4 space-y-1">
          {NAV.map(item => {
            const ativo = item.href === '/app' ? pathname === '/app' : pathname.startsWith(item.href)
            return (
              <Link key={item.href} href={item.href} onClick={() => setAberto(false)}
                className="flex items-center gap-3 px-3 py-2.5 rounded-[14px] text-[13px] font-medium transition-all duration-200"
                style={{
                  background: ativo ? 'var(--glass-bg)' : 'transparent',
                  color: ativo ? 'var(--text-1)' : 'var(--text-3)',
                  border: ativo ? '1px solid var(--border)' : '1px solid transparent',
                }}>
                <span style={{ color: ativo ? 'var(--ink-primary)' : 'inherit' }}><Icone d={item.icon} /></span>
                {item.label}
              </Link>
            )
          })}
        </nav>

        <div className="px-3 pb-6 pt-4 space-y-2" style={{ borderTop: '1px solid var(--border)' }}>
          <Link href="/app/conta" onClick={() => setAberto(false)} className="block px-3 py-3 rounded-[14px]" style={{ background: 'var(--glass-bg)' }}>
            <div className="flex items-center justify-between mb-2">
              <span className="text-[11px] font-semibold" style={{ color: 'var(--ink-gold)' }}>Plano {conta.plano.nome}</span>
              <span className="text-[10px]" style={{ color: 'var(--text-3)' }}>{conta.uso.pecas_mes}/{conta.uso.limite_pecas_mes}</span>
            </div>
            <div className="h-1.5 rounded-full overflow-hidden" style={{ background: 'var(--border)' }}>
              <div className="h-full rounded-full" style={{ width: `${pct}%`, background: pct >= 90 ? 'var(--rose)' : 'var(--ink-primary)' }} />
            </div>
            <p className="text-[10px] mt-1.5" style={{ color: 'var(--text-3)' }}>peças neste mês</p>
          </Link>
          <p className="px-3 text-[11px] truncate" style={{ color: 'var(--text-2)' }}>{conta.email}</p>
          <button onClick={sair} className="w-full flex items-center gap-2.5 px-3 py-2 rounded-[14px] text-[13px]" style={{ color: 'var(--text-3)' }}>
            <Icone d={ICON.sair} /> Encerrar sessão
          </button>
        </div>
      </aside>
    </>
  )
}
