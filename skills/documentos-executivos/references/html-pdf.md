# HTML → PDF: componentes e ajustes

## Componentes do template (`assets/template-relatorio.html`)

| Classe | Uso |
|---|---|
| `.cover` | Capa: barra de cor, marca, título, subtítulo, quadro "o que este documento pede" e bloco de metadados no rodapé |
| `.section` | Uma seção por página em modo fluxo (`break-before: page`) |
| `.page` + `.body` + `.foot` | Modo página fixa (266 mm) com rodapé próprio; usar `--no-footer` no script |
| `.callout` (`.warn`, `.bad`, `.navy`) | Quadros com borda lateral colorida: resposta curta, alerta, risco, nota |
| `.kpis` > `.kpi` | Linha de 3 a 4 indicadores grandes |
| `table` com `td.k`, `td.bad`, `td.good`, `.tag.crit/.alta/.media` | Tabelas comparativas com célula-chave, destaque vermelho/verde e etiqueta de urgência |
| `.concl` | Conclusões numeradas com círculo |
| `.flow` > `.node` (`.bad`, `.good`, `.agent`) + `.arrow` | Diagrama de caixas e setas para fluxos (dinheiro, processo) |
| `.timeline` > `.tl` (`.t2`, `.t3`) | Três colunas de plano (30 dias, 90 dias, longo prazo) |
| `.cols` | Duas colunas de texto ou tabela + texto |

## Escolhendo o modo

- **Fluxo** é o padrão: menos trabalho, numeração automática, sem risco de conteúdo escondido. Só controle as quebras com `.section` e `break-inside: avoid`.
- **Página fixa** quando o usuário quer "cada tema em uma página" com layout fechado, ou quando o rodapé precisa de texto diferente por página. Custo: cada página precisa caber em 266 mm. Se transbordar, o conteúdo invade a página seguinte por cima do cabeçalho dela; por isso a conferência visual é obrigatória.

## Quando uma página transborda (modo fixo) ou uma tabela fica alta demais

Na ordem, do mais barato ao mais caro:
1. Encurtar o texto das células (é o que mais rende: uma linha a menos em cada célula de 12 linhas economiza 15 mm).
2. Reduzir `table { font-size }` de 8.3 para 8.1 pt e `padding` de 1.4 para 1.2 mm.
3. Juntar duas colunas estreitas em uma (`td.k` com `<span class="ex">` para o subtítulo) — colunas estreitas quebram palavras e triplicam a altura da linha.
4. Tirar o parágrafo `.lead` da seção.
5. Mover um quadro para a página seguinte, ou dividir a seção em duas.

## Fontes

Segoe UI é do sistema e sempre funciona. Para Google Fonts, inclua o `<link>` no `<head>`; o `render_pdf.py` espera `document.fonts.ready` e mais 300 ms antes de imprimir. Se a fonte não carregar (sem internet), o Chrome cai para a fonte seguinte da lista, então deixe sempre uma alternativa do sistema em `font-family`.

## Cores

Os tokens (`--navy`, `--teal`, `--amber`, `--red` e fundos) foram escolhidos para leitura impressa e em tela. Para outro cliente, troque só o `:root`; os componentes seguem.

## Conferência

O script gera `p1.png … pN.png`. Abra todos com Read. O que procurar: rodapé sobreposto ao título da página seguinte (transbordo), tabela cortada no meio de uma linha, página com mais de um terço vazio (mova conteúdo), quadro `.callout` partido entre páginas (falta `break-inside: avoid` em um contêiner pai).
