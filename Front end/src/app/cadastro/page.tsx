'use client'

import { useState } from 'react'
import { useRouter } from 'next/navigation'
import Link from 'next/link'
import { supabase } from '@/lib/supabase'
import Button from '@/components/ui/Button'

export default function CadastroPage() {
  const [email, setEmail] = useState('')
  const [senha, setSenha] = useState('')
  const [aceite, setAceite] = useState(false)
  const [loading, setLoading] = useState(false)
  const [erro, setErro] = useState('')
  const [confirmar, setConfirmar] = useState(false)
  const router = useRouter()

  const enviar = async (e: React.FormEvent) => {
    e.preventDefault()
    if (senha.length < 8) { setErro('A senha precisa ter pelo menos 8 caracteres.'); return }
    if (!aceite) { setErro('É preciso aceitar os Termos e a Política de Privacidade.'); return }
    setLoading(true); setErro('')
    const { data, error } = await supabase.auth.signUp({
      email, password: senha,
      options: { emailRedirectTo: `${window.location.origin}/app` },
    })
    setLoading(false)
    if (error) { setErro(error.message.includes('registered') ? 'Este e-mail já tem conta. Faça login.' : error.message); return }
    if (data.session) router.push('/app')
    else setConfirmar(true)
  }

  return (
    <div className="min-h-screen flex items-center justify-center px-4 py-12" style={{ background: 'var(--bg-deep)' }}>
      <div style={{ width: '100%', maxWidth: 420 }}>
        <div className="text-center mb-8">
          <h1 className="text-xl font-bold mb-1" style={{ color: 'var(--text-1)' }}>Criar conta no Leitor ADV</h1>
          <p className="text-[13px]" style={{ color: 'var(--text-3)' }}>Grátis. 15 peças por mês, sem cartão.</p>
        </div>
        <div className="glass rounded-[24px] p-7">
          {confirmar ? (
            <div className="text-center py-4 space-y-2">
              <p className="text-sm font-semibold" style={{ color: 'var(--text-1)' }}>Confirme seu e-mail</p>
              <p className="text-[13px]" style={{ color: 'var(--text-2)' }}>Enviamos um link para <b>{email}</b>. Clique nele para ativar a conta.</p>
            </div>
          ) : (
            <form onSubmit={enviar} className="space-y-5">
              <label className="block">
                <span className="eyebrow mb-2 block">E-mail profissional</span>
                <input type="email" required className="input-field" value={email} onChange={e => setEmail(e.target.value)} placeholder="voce@escritorio.com.br" autoComplete="email" />
              </label>
              <label className="block">
                <span className="eyebrow mb-2 block">Senha</span>
                <input type="password" required minLength={8} className="input-field" value={senha} onChange={e => setSenha(e.target.value)} placeholder="mínimo 8 caracteres" autoComplete="new-password" />
              </label>
              <label className="flex items-start gap-2 text-[12px] cursor-pointer" style={{ color: 'var(--text-2)' }}>
                <input type="checkbox" checked={aceite} onChange={e => setAceite(e.target.checked)} className="mt-0.5" />
                <span>Li e aceito os <Link href="/termos" className="underline" target="_blank">Termos de Uso</Link> e a <Link href="/privacidade" className="underline" target="_blank">Política de Privacidade</Link>.</span>
              </label>
              {erro && <p className="text-[12px] px-3 py-2 rounded-xl" style={{ background: 'oklch(0.68 0.14 20 / 0.12)', color: 'var(--rose)' }}>{erro}</p>}
              <Button type="submit" className="w-full" loading={loading}>{loading ? 'Criando...' : 'Criar conta grátis'}</Button>
              <p className="text-[11px] text-center" style={{ color: 'var(--text-3)' }}>Recebeu convite de um escritório? Use o mesmo e-mail do convite.</p>
            </form>
          )}
        </div>
        <p className="text-center text-[12px] mt-5" style={{ color: 'var(--text-3)' }}>
          Já tem conta? <Link href="/login" style={{ color: 'var(--ink-primary)' }}>Entrar</Link>
        </p>
      </div>
    </div>
  )
}
