'use client'

import { ContaProvider } from '@/lib/useConta'
import { ToastProvider } from '@/components/ui/Toast'
import AppSidebar from '@/components/ui/Sidebar'

export default function AppLayout({ children }: { children: React.ReactNode }) {
  return (
    <ToastProvider>
      <ContaProvider>
        <div className="min-h-screen" style={{ background: 'var(--bg-deep)' }}>
          <AppSidebar />
          <main className="lg:ml-[232px] pt-14 lg:pt-0 min-h-screen flex flex-col">{children}</main>
        </div>
      </ContaProvider>
    </ToastProvider>
  )
}
