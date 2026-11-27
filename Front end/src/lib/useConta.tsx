'use client'

import { createContext, useCallback, useContext, useEffect, useState } from 'react'
import { useRouter } from 'next/navigation'
import { supabase } from './supabase'
import { api, ApiError, Conta } from './api'

interface Ctx { conta: Conta | null; recarregar: () => Promise<void>; sair: () => Promise<void> }
const ContaCtx = createContext<Ctx>({ conta: null, recarregar: async () => {}, sair: async () => {} })

export const useConta = () => useContext(ContaCtx)

/** Guarda de rota: sem sessão → /login. Carrega a conta (plano, uso, papel). */
export function ContaProvider({ children }: { children: React.ReactNode }) {
  const [conta, setConta] = useState<Conta | null>(null)
  const [erro, setErro] = useState('')
  const router = useRouter()

  const recarregar = useCallback(async () => {
    try {
      setConta(await api<Conta>('/me'))
      setErro('')
    } catch (e) {
      if (e instanceof ApiError && e.status === 401) {
        await supabase.auth.signOut()
        router.replace('/login')
      } else setErro(e instanceof Error ? e.message : 'Erro ao carregar a conta.')
    }
  }, [router])

  useEffect(() => {
    supabase.auth.getSession().then(({ data: { session } }) => {
      if (!session) router.replace('/login')
      else recarregar()
    })
    const { data: sub } = supabase.auth.onAuthStateChange((evt) => {
      if (evt === 'SIGNED_OUT') router.replace('/login')
    })
    return () => sub.subscription.unsubscribe()
  }, [recarregar, router])

  const sair = async () => { await supabase.auth.signOut(); router.replace('/login') }

  if (!conta) {
    return (
      <div className="min-h-screen flex flex-col items-center justify-center gap-4 px-6 text-center">
        {erro ? (
          <>
            <p className="text-sm" style={{ color: 'var(--text-1)' }}>{erro}</p>
            <button className="btn btn-ghost" onClick={recarregar}>Tentar novamente</button>
          </>
        ) : (
          <span className="w-6 h-6 border-2 border-t-transparent rounded-full"
            style={{ borderColor: 'var(--ink-primary)', animation: 'spin 0.8s linear infinite' }} />
        )}
      </div>
    )
  }
  return <ContaCtx.Provider value={{ conta, recarregar, sair }}>{children}</ContaCtx.Provider>
}
