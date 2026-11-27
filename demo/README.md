# Processos demo (fictícios)

Cinco PDFs inventados para testar o Leitor ADV de ponta a ponta. Nenhum nome, CPF, CNPJ ou número de processo é real.

| Arquivo | Caminho no sistema | Resultado esperado |
|---|---|---|
| `1_peticao_inicial_civel.pdf` | texto nativo | Petição Inicial · Cível/Consumidor · CNJ 1004567-21.2026.8.26.0100 · 5 pedidos (tutela, inexistência do débito, danos morais R$ 15 mil...) |
| `2_reclamacao_trabalhista.pdf` | texto nativo | Reclamação Trabalhista · Trabalhista · João Pedro Lima × Logística Rápida |
| `3_contrato_prestacao_servicos.pdf` | texto nativo | Contrato · Contratual · Clínica Vida Plena × TechMed · sem número de processo |
| `4_sentenca_escaneada.pdf` | OCR (≈95% de confiança) | Sentença · Consumidor · Carlos Mendes × Operadora Conecta |
| `5_foto_ilegivel_celular.pdf` | OCR (≈16% de confiança) | **Falha → Fila de revisão**, sem gastar chamada de IA |

Roteiro de demonstração (5 minutos):
1. Arraste os 5 arquivos de uma vez na tela **Peças**.
2. Mostre a extração da petição: partes, CNJ e pedidos.
3. Abra **Fila de revisão (1)**, abra a foto ilegível, clique em **Abrir PDF original**, corrija e use **Salvar e marcar revisado**.
4. Busque por "Banco Horizonte" e exporte o CSV (plano Profissional ou superior).

Para gerar de novo: `pip install reportlab pillow && python demo/gerar_demos.py`
