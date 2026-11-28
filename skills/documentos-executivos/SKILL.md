---
name: documentos-executivos
description: Produz documentos prontos para enviar a sócios, clientes ou equipe, em PDF (a partir de HTML com layout de relatório executivo) ou em Word (.docx com caixas de resposta, tabelas e checklists), e confere o resultado renderizado antes de entregar. Use sempre que o usuário pedir um PDF, um Word, um relatório, diagnóstico, proposta, questionário, formulário, memorando, sumário executivo, apresentação em documento, ou qualquer arquivo para "mandar para" alguém, mesmo que não diga o formato. Use também quando pedirem para transformar uma pesquisa ou análise em documento de leitura fácil, ou para revisar e regenerar um documento já criado com esta skill.
---

# Documentos executivos (PDF e Word)

Fluxo testado no Windows deste usuário. Não há LibreOffice, pandoc, pdftoppm nem reportlab na máquina; o que existe e funciona é Chrome, Playwright para Python, pypdfium2 + Pillow, python-docx e o Word instalado (via COM). Os scripts desta skill usam só isso.

## Escolha do formato

| Pedido | Formato | Por quê |
|---|---|---|
| Relatório, diagnóstico, proposta, resumo executivo, benchmark, plano | **PDF via HTML** | Layout controlado, tabelas e quadros coloridos, fica igual em qualquer tela |
| Questionário, formulário, minuta, qualquer coisa que o leitor vai **editar e devolver** | **Word (.docx)** | O leitor escreve dentro do arquivo |
| Texto para colar em WhatsApp ou e-mail | **.txt junto com o arquivo** | O usuário costuma pedir isso como alternativa |

Se o pedido não deixa claro, PDF é o padrão para leitura e Word para resposta.

**Onde o leitor vai ler decide o tamanho da página.** Se o pedido diz que o leitor lê no celular, não use A4: renderize em formato de tela com `--pagina 110x196`, texto-base de 11 pt ou mais, uma coluna, tabelas de no máximo 3 colunas e nenhum texto abaixo de 8 pt. A4 fica para impressão e leitura no computador. *(Avaliação de 28/11/2026: o PDF em A4 pedido para celular exigia zoom; a versão em tela foi mais legível.)*

## Regras de conteúdo que valem para os dois formatos

- **Curto vence.** Documento executivo tem 6 a 8 páginas; questionário tem no máximo 10 perguntas. O leitor típico é sócio ou cliente com pouco tempo. Se o material é maior, corte e ofereça o detalhe como anexo ou "disponível a quem quiser aprofundar".
- **Fato e opinião separados.** O que veio de fonte (lei, estudo, site) fica afirmado; o que é dedução recebe marcação como "[est.]" ou "a confirmar". Antes de entregar, liste para o usuário as afirmações que dependem de fatos ainda não confirmados. Num documento para sócios exigentes, um erro de fato desqualifica o documento inteiro.
- **Capa diz o que o documento pede e o que não pede.** Se ele não pede decisão, diga isso na capa; se pede, diga em quanto tempo.
- **Nunca escreva número de conta bancária, senha ou CPF** em documento que vai circular. Banco e agência bastam.
- **Perguntas para terceiros são fechadas**: opções para marcar, "aproximado serve", "não sei é resposta válida", prazo sugerido. Perguntas abertas não voltam.

## Fluxo para PDF

1. **Escreva o HTML** a partir de `assets/template-relatorio.html`. Copie o arquivo para a pasta de entregáveis do projeto e substitua o conteúdo de exemplo. O template traz os tokens de cor, capa, rodapé, quadros (callout), indicadores (kpi), tabelas com destaque, etiquetas de urgência, linha do tempo e diagrama de fluxo. Fontes: Segoe UI (sistema) por padrão; Google Fonts funciona se o script esperar `document.fonts.ready` (o `render_pdf.py` já espera).
2. **Escolha o modo de paginação** (os dois estão no CSS do template):
   - `modo fluxo` (padrão): conteúdo corre, cada `<section class="section">` começa em página nova, e o rodapé com "Página X de Y" é desenhado pelo Playwright. Use `break-inside: avoid` em tabelas, quadros e linhas.
   - `modo página fixa`: cada `<div class="page">` tem 266 mm de altura e rodapé próprio. Só use quando precisar garantir "uma seção por página" com layout fechado; nesse modo passe `--no-footer` ao script para não duplicar rodapé.
3. **Renderize**: `python <skill>/scripts/render_pdf.py entrada.html saida.pdf --footer-left "Nome · Mês de 2026 · Confidencial"`. O script imprime o número de páginas e gera as pré-visualizações em PNG na pasta de rascunho.
4. **Olhe todas as páginas** com a ferramenta Read nos PNGs. Procure: texto vazando para a página seguinte, rodapé sobreposto, tabela cortada, página quase vazia. Ajuste o HTML e renderize de novo até fechar. Não entregue sem essa conferência; o Chrome não avisa quando o conteúdo transborda.
5. **Entregue** com o caminho do PDF e do HTML (o HTML fica ao lado para ajustes de texto pelo usuário).

Detalhes dos componentes e dicas de ajuste de altura em `references/html-pdf.md`.

## Fluxo para Word

1. **Escreva um script Python** com python-docx usando os auxiliares de `scripts/docx_helpers.py` (`shade`, `row_height`, `heading`, `question_box`, `intro`). O padrão de questionário é: cabeçalho, "por que estou perguntando", "como responder", blocos com título, e para cada pergunta uma tabela de 1 coluna com a pergunta sombreada em cima e uma caixa de resposta vazia embaixo (2 a 3 cm de altura). Opções aparecem como "☐ texto".
2. **Gere o .docx** e, se o usuário puder receber texto puro, grave também um `.txt` com a mesma sequência formatada para WhatsApp (negrito com asteriscos, opções como (a) (b) (c)).
3. **Confira**: `python <skill>/scripts/docx_to_pdf.py arquivo.docx` converte via Word (COM) e gera PNGs de pré-visualização. Olhe as páginas. Sem essa etapa você não sabe como o Word quebrou as páginas.
4. **Entregue** o .docx (e o .txt) com uma frase dizendo quais perguntas são as mais importantes, para o usuário poder mandar só essas por mensagem se quiser.

O uso típico dos auxiliares (cabeçalho, introdução, blocos e caixas de pergunta) está no topo de `scripts/docx_helpers.py`.

## O que dizer ao entregar

Uma linha nomeando o público ("Escrito para: os sócios que acompanham a operação"), uma frase dizendo que todas as páginas renderizadas foram conferidas por imagem (e o que foi corrigido nelas, se algo foi), o caminho dos arquivos, a estrutura em 3 a 6 itens, e os pontos que o usuário precisa validar antes de enviar. Se algum conteúdo depende de resposta que ainda não veio, diga isso explicitamente e recomende segurar o envio.
