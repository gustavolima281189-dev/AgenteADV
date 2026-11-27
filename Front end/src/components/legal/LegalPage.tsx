import Link from 'next/link'

export default function LegalPage({ titulo, atualizado, children }: { titulo: string; atualizado: string; children: React.ReactNode }) {
  return (
    <div className="min-h-screen px-4 sm:px-6 py-16" style={{ background: 'var(--bg-deep)' }}>
      <article className="max-w-2xl mx-auto space-y-5 text-[14px] leading-relaxed" style={{ color: 'var(--text-2)' }}>
        <Link href="/" className="text-[12px]" style={{ color: 'var(--ink-primary)' }}>← Leitor ADV</Link>
        <h1 className="text-3xl">{titulo}</h1>
        <p className="text-[12px]" style={{ color: 'var(--text-3)' }}>Última atualização: {atualizado}. Modelo-base — revise com seu jurídico antes de publicar.</p>
        {children}
      </article>
    </div>
  )
}

export const H = ({ children }: { children: React.ReactNode }) => (
  <h2 className="text-lg pt-4" style={{ color: 'var(--text-1)' }}>{children}</h2>
)
