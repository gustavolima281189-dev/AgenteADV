'use client'

import { createContext, useCallback, useContext, useState } from 'react'

type Tipo = 'ok' | 'erro'
interface Item { id: number; tipo: Tipo; texto: string }
const ToastCtx = createContext<(texto: string, tipo?: Tipo) => void>(() => {})

export const useToast = () => useContext(ToastCtx)

export function ToastProvider({ children }: { children: React.ReactNode }) {
  const [itens, setItens] = useState<Item[]>([])
  const mostrar = useCallback((texto: string, tipo: Tipo = 'ok') => {
    const id = Date.now() + Math.random()
    setItens(xs => [...xs, { id, tipo, texto }])
    setTimeout(() => setItens(xs => xs.filter(x => x.id !== id)), tipo === 'erro' ? 7000 : 3500)
  }, [])
  return (
    <ToastCtx.Provider value={mostrar}>
      {children}
      <div className="fixed bottom-4 right-4 left-4 sm:left-auto z-[60] flex flex-col gap-2 items-end" role="status" aria-live="polite">
        {itens.map(t => (
          <div key={t.id} className="glass px-4 py-3 text-[13px] max-w-sm w-full sm:w-auto"
            style={{
              animation: 'fade-up 0.3s cubic-bezier(0.22,1,0.36,1) forwards',
              color: 'var(--text-1)',
              borderColor: t.tipo === 'erro' ? 'oklch(0.68 0.14 20 / 0.4)' : 'oklch(0.68 0.14 155 / 0.4)',
              background: 'rgba(8,19,42,0.95)',
            }}>
            {t.texto}
          </div>
        ))}
      </div>
    </ToastCtx.Provider>
  )
}
