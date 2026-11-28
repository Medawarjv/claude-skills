---
name: montar-apresentacao
description: "Monta apresentações e documentos de apresentação (slides 16:9, plano ou proposta em A4 para sócios, versão curta para celular), com narrativa de páginas cujo título é a conclusão, o visual padrão desta skill e conferência página a página. Use sempre que o usuário pedir apresentação, slides, deck, \"material para a reunião\", plano ou proposta para sócios/investidores/clientes, \"versão para celular\", \"versão executiva\", ou pedir para melhorar a narrativa ou o visual de um material desses, mesmo que não diga \"apresentação\". Para questionário, minuta ou arquivo que o leitor vai editar, use documentos-executivos."
---

# Montar apresentação

Método destilado de um plano de retomada para sócios que passou por mais de 20 versões. A maior parte do retrabalho veio de três coisas: mexer no visual antes do texto, decidir sozinho o que o documento deve pedir, e acrescentar elementos que complicavam a leitura. A ordem abaixo existe para evitar isso.

## Ordem de trabalho

1. **Material interno primeiro, completo.** Se há muita análise, junte tudo num documento interno (extenso, pode nomear suspeitas) antes de cortar para o público. A versão que circula é um recorte dele, não um texto novo. Antes de perguntar algo ao usuário, procure a resposta no material.
2. **Defina o recorte.** Público (quem lê, quem é leigo, quem é citado e também lê), onde lê (celular, reunião, impresso), o que o documento pede e o que ele não pede, quem assina. Pergunte só o que não der para deduzir.
3. **Roteiro: a lista de títulos.** Um título por página, em frase inteira que já é a conclusão ("A venda caiu 14% e os custos ficaram do mesmo tamanho", não "Resultados"). Lidos em sequência, os títulos contam a história. Mostre o roteiro antes de montar.
4. **Texto antes do visual.** O usuário revisa o texto primeiro. Não gaste rodada com estética enquanto a história muda.
5. **Protótipo visual de 2 ou 3 páginas** quando o visual ou o formato for novo. Espere a aprovação antes de montar o resto.
6. **Montagem completa**, renderização e conferência por imagem de todas as páginas.
7. **Duas revisões de leitor** (abaixo), depois a leitura do usuário e de quem mais ele indicar.
8. **Versão curta para celular**, só depois que o texto principal estabilizar, porque toda mudança passa a ser feita em dois lugares.

## Formato

| Situação | Formato | Modelo | Renderizar com |
|---|---|---|---|
| O leitor lê sozinho, primeiro no celular | A4 em pé (padrão para sócios) | `assets/a4.html` | `documentos-executivos/scripts/render_pdf.py` com `--footer-left` |
| Alguém vai apresentar em reunião | Slides 16:9 | `assets/slides.html` | `scripts/render_paginas.py` |
| Resumo para quem tem 4 minutos | Telas de 90 × 180 mm | `assets/celular.html` | `scripts/render_paginas.py` |

Na dúvida entre A4 e slides: se ninguém marcou reunião, A4. Os mesmos blocos viram slides depois, com menos texto por página. Se o usuário precisar de `.pptx` editável, use a skill de pptx e mantenha o roteiro e as regras daqui.

## Estrutura que funciona (proposta ou plano)

Capa (título curto e simples, 3 números, assinatura, como ler) → Em resumo (quem tem 2 minutos lê só esta) → o que aconteceu → o que ainda não se sabe → o plano → uma página por passo → resultado esperado e como acompanhar → o que pedimos a cada um → notas e abertura para sugestões.

- Capa e "Em resumo" bastam sozinhas.
- Cada página tem uma mensagem. Fecha, quando ajuda, com uma faixa "O que isso quer dizer".
- O mesmo número ou argumento aparece uma vez (o resumo é a exceção). Repetição foi a primeira queixa de um leitor.
- O fim fica aberto: é uma primeira versão, qualquer um pode sugerir, a revisada circula antes de valer.
- Plano sem marco de revisão fica solto: inclua uma data de checkpoint.

## Texto

- Tom neutro e propositivo. O que falta aparece como "ainda não existe" ou como pergunta, nunca como culpa.
- O que não está confirmado leva asterisco, e a própria página explica o asterisco. Sem explicação, tire o asterisco.
- Causa que não dá para provar vira pergunta. Épocas passadas não são apresentadas como situação atual.
- Termos do negócio que o leitor usa (CMV, folha, DRE, ficha técnica) ficam, explicados uma vez. Trocar por perífrases soa como subestimar o leitor.
- Sugestão em área que o usuário não domina ou não tem certeza vai em tom de sugestão ("vale repensar"), sem afirmar o que a empresa não faz.
- Metas realistas para o lugar e o negócio, ditas como meta ("chegar a 32–35%"), sem apelar a "empresas do setor".
- Não escrever o que é decisão de outro (como o operador mexe na equipe, como vai financiar). O documento diz o que se cobra.
- Soluções à altura do posicionamento da marca: o que é aceitável numa casa popular pode não ser numa premium.
- Pense na exceção de cada regra proposta (evento, desconto por volume): "orçamento com exceção registrada" sobrevive melhor que "teto".
- Não citar como fonte conversa privada, mensagem de terceiros ou versão que o leitor não recebeu.
- Nada de senha, CPF, número de conta ou dado de outra empresa. Veja as regras de circulação no CLAUDE.md do projeto, que valem acima destas.
- Número redondo e premissa razoável servem. Precisão técnica que atrapalha a história sai.
- `R$&nbsp;` sempre: o "R$" e o número nunca se separam. Confira também dentro de gráficos.

## Visual

**Slide que vai para TV ou projetor se lê de longe.** Texto de apoio com 14 pt ou mais (no `slides.html`, aumentar `body`, `.nota`, `.fato .l` e as tabelas), no máximo 3 a 4 itens por slide, um número em destaque por slide, e o espaço da página ocupado pelo conteúdo, não por margem vazia. Se o slide ficou com mais da metade vazia, junte com o vizinho ou aumente o tamanho. Nunca repita o mesmo conteúdo duas vezes no mesmo slide (por exemplo, os passos numa lista e de novo numa linha do tempo). *(Avaliação de 28/11/2026: o deck feito com esta skill acertou todos os critérios, mas tinha texto de apoio pequeno para TV, três slides com sobra de espaço e um slide repetindo os mesmos passos.)*

Padrão completo e componentes em `references/padroes.md`; leia antes de montar. O essencial:

- Título em serifa com barra dourada à esquerda. Um acento só (dourado), azul para estrutura, cinza para apoio.
- Tabelas leves, com filetes. Nada de pílulas, etiquetas de status, emoji, travessão, fotos de banco ou infográfico decorativo.
- Positivo e negativo se marcam com um traço fino verde ou vermelho perto do número, nunca na cor da fonte. Se a marca pesar, tire.
- Gráfico com uma ideia só. Antes de somar série, rótulo ou variação percentual, pergunte se a página fica mais fácil de ler; análise vertical e horizontal em tudo já foi testada e rejeitada.
- Informação secundária (como o % ao lado do valor) entra menor e em cinza, na mesma célula.

## Renderizar e conferir

```
python ~/.claude/skills/documentos-executivos/scripts/render_pdf.py entrada.html "saida v1.pdf" --footer-left "Assunto · Público · Mês de 2026"
python ~/.claude/skills/montar-apresentacao/scripts/render_paginas.py entrada.html "saida v1.pdf"
```

O segundo lê o tamanho do `@page` do HTML, avisa a sobra ou o estouro de cada `.pg` e gera PNGs. Abra **todos** os PNGs com Read: o Chrome não avisa quando um texto é cortado ou encobre outro.

- O HTML é a fonte. Texto-base em Markdown, se houve, deixa de valer quando o HTML nasce.
- Cada rodada gera um número novo de versão (PDF aberto no leitor não deixa sobrescrever, e o usuário compara versões). Apague versões velhas só com o OK dele.
- Registre no arquivo de retomada do projeto: versão atual, o que mudou, o que foi rejeitado. Item rejeitado não volta na sessão seguinte.

## Revisões antes de entregar

1. **Leitor de carreira:** releia como um sócio executivo que não participou. Que pergunta óbvia fica sem resposta? Onde a narrativa se contradiz? Onde se perde? Aponte só o que muda a leitura, não diferença pequena de conta.
2. **Contas e consistência:** refaça as somas e confira que o mesmo número aparece igual em todas as páginas e versões.

Se o usuário disser que uma parte "ficou confusa, mudou muito do que era", volte ao texto anterior e ajuste pouco, em vez de reescrever de novo. Mudança pedida num ponto se faz só nele.

## Ao entregar

Uma linha com o público ("Escrito para: ..."), o caminho do PDF e do HTML, o que mudou, o que depende de confirmação. Nunca enviar: quem envia é o usuário. Se ele pedir a mensagem que acompanha o material, redija o texto na conversa, pronto para ele colar.
