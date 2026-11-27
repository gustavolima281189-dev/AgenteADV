import LegalPage, { H } from '@/components/legal/LegalPage'

export const metadata = { title: 'Termos de Uso — Leitor ADV' }

export default function Termos() {
  return (
    <LegalPage titulo="Termos de Uso" atualizado="novembro de 2026">
      <H>1. O serviço</H>
      <p>O Leitor ADV extrai, de forma automatizada, dados estruturados de documentos jurídicos enviados em PDF (tipo, área, partes, número do processo, pedidos e síntese). É uma ferramenta de <b>triagem</b>: não presta consultoria jurídica e não substitui a leitura e a análise por profissional habilitado.</p>
      <H>2. Responsabilidade pelo conteúdo</H>
      <p>O usuário declara ter base legal para tratar os documentos que envia, incluindo dados pessoais de terceiros neles contidos, e é responsável por conferir os dados extraídos antes de usá-los. A extração automática pode conter erros; peças com leitura incerta são sinalizadas para revisão.</p>
      <H>3. Planos e pagamento</H>
      <p>Os planos, limites mensais e preços vigentes estão na página de planos. Assinaturas são cobradas mensalmente por cartão, via Stripe, e podem ser canceladas a qualquer momento; o acesso pago permanece até o fim do período já pago. Peças não utilizadas no mês não acumulam.</p>
      <H>4. Uso aceitável</H>
      <p>É vedado enviar conteúdo ilícito, tentar burlar limites técnicos, acessar dados de outros escritórios ou usar o serviço para fins contrários à ética profissional.</p>
      <H>5. Disponibilidade</H>
      <p>Empregamos esforços razoáveis para manter o serviço disponível, sem garantia de funcionamento ininterrupto. Manutenções programadas serão comunicadas quando possível.</p>
      <H>6. Encerramento</H>
      <p>O usuário pode excluir a conta a qualquer momento em Conta → Excluir conta. A exclusão remove definitivamente documentos, análises e arquivos do escritório.</p>
      <H>7. Foro</H>
      <p>Aplica-se a legislação brasileira. Fica eleito o foro do domicílio do contratante consumidor ou, nos demais casos, o da sede do fornecedor.</p>
    </LegalPage>
  )
}
