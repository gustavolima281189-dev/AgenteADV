export default function PageHeader({ eyebrow, titulo, acao }: { eyebrow: string; titulo: string; acao?: React.ReactNode }) {
  return (
    <header className="lg:sticky lg:top-0 z-10 flex items-center justify-between gap-4 px-4 sm:px-8 py-5"
      style={{ borderBottom: '1px solid var(--border)', background: 'rgba(5,13,26,0.75)', backdropFilter: 'blur(16px)' }}>
      <div className="min-w-0">
        <p className="eyebrow mb-0.5">{eyebrow}</p>
        <h1 className="text-lg font-bold truncate" style={{ color: 'var(--text-1)' }}>{titulo}</h1>
      </div>
      {acao}
    </header>
  )
}
