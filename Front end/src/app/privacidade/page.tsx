import LegalPage, { H } from '@/components/legal/LegalPage'

export const metadata = { title: 'Política de Privacidade — Leitor ADV' }

export default function Privacidade() {
  return (
    <LegalPage titulo="Política de Privacidade" atualizado="novembro de 2026">
      <H>Papéis (LGPD)</H>
      <p>Quanto aos documentos enviados, o escritório usuário é o <b>controlador</b> e o Leitor ADV atua como <b>operador</b>, tratando os dados apenas para executar a extração solicitada. Quanto aos dados de cadastro (e-mail, plano, faturamento), o Leitor ADV é controlador.</p>
      <H>O que tratamos</H>
      <p>E-mail e credenciais de acesso; o PDF enviado e o texto extraído dele; os dados estruturados resultantes; registros técnicos de uso (data, volume, erros). Dados de cartão são processados exclusivamente pelo Stripe e não passam por nossos servidores.</p>
      <H>Para que</H>
      <p>Prestar o serviço, controlar limites do plano, cobrar a assinatura, dar suporte e garantir a segurança. Não vendemos dados nem os usamos para publicidade.</p>
      <H>Inteligência artificial</H>
      <p>O texto extraído é enviado a um provedor de modelo de linguagem contratado, apenas para gerar a estrutura da peça, sob termos que vedam o uso dos dados para treinamento. Nenhum dado é compartilhado entre escritórios.</p>
      <H>Armazenamento e segurança</H>
      <p>Os dados ficam em banco e armazenamento de arquivos com acesso restrito por escritório (isolamento por linha) e criptografia em trânsito. O PDF original fica em repositório privado, acessível apenas por links temporários gerados a pedido de membros autorizados.</p>
      <H>Retenção</H>
      <p>Mantemos os dados enquanto a conta existir, observado o histórico do plano contratado. Ao excluir uma peça ou a conta, os dados e arquivos são apagados definitivamente, salvo obrigação legal de guarda.</p>
      <H>Seus direitos</H>
      <p>Você pode acessar, corrigir, exportar e excluir seus dados pelo próprio sistema ou solicitando pelo canal de contato. Titulares de dados presentes nos documentos devem dirigir-se ao escritório controlador.</p>
    </LegalPage>
  )
}
