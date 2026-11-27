import { createClient } from '@supabase/supabase-js'

// Usado só para AUTENTICAÇÃO no navegador. Dados passam pela API do backend.
export const supabase = createClient(
  process.env.NEXT_PUBLIC_SUPABASE_URL || 'https://placeholder.supabase.co',
  process.env.NEXT_PUBLIC_SUPABASE_ANON_KEY || 'placeholder'
)
