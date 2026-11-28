---
name: oportunidades-leilao
description: "Mapeia as melhores oportunidades de compra em leilão de imóveis no Brasil. Varre os sites de leilão (lista oficial da Caixa, Zuk, Mega, Frazão, Biasi, Sodré Santoro, Superbid, portais de Santander/Itaú/Bradesco/BB e agregadores), compara cada lote com o preço de venda comum do bairro (ZAP, QuintoAndar, VivaReal, OLX, Imovelweb, Loft), cruza com dados de valorização e crescimento das cidades (FipeZAP, IGMI-R, Índice de Aluguel QuintoAndar, CBIC, Secovi, IBGE) e entrega um ranking com margem calculada, lance teto e próximo passo. Use sempre que o usuário pedir para \"procurar leilões\", \"achar oportunidades\", \"garimpar\", \"quais leilões valem a pena\", \"mapear imóveis em leilão em tal cidade\", \"onde está valendo a pena comprar\", \"quais cidades estão valorizando\", \"o que tem na Caixa/Zuk/Mega\", comparar leilão com o mercado de uma região, ou pedir um radar ou relatório de leilões, mesmo sem usar a palavra \"leilão\". Para avaliar a fundo um único imóvel já escolhido use avaliacao-imoveis; esta skill é a garimpagem que vem antes."
argument-hint: "[recorte: cidade/região, tipo de imóvel, faixa de preço, prazo]"
---

# Oportunidades em leilão de imóveis

Pedido: $ARGUMENTS

Responder em pt-BR, direto. O produto é um **ranking curto de lotes que valem lance**, cada um com margem calculada contra o preço de venda do bairro, e o contexto de valorização da cidade que sustenta a tese. O usuário compra em leilão para revender (ou alugar e revender). Ele não quer uma lista de anúncios: quer saber onde está o dinheiro, quanto é, e o que fazer amanhã. "Nada fecha neste recorte, e o motivo é este" também é resposta válida, e melhor quanto mais cedo sair.

## Como esta skill se encaixa

Esta skill faz o **funil**: de centenas de lotes para 5 a 10 candidatos com conta de margem e contexto de mercado. O aprofundamento de cada finalista já tem dono, e não se refaz aqui:

- **avaliacao-imoveis** (skill): valor de mercado fino de um lote, com ITBI, matrículas e comparáveis homogeneizados.
- **Complementos opcionais do projeto do usuário**, se ele tiver: um agente jurídico de leilão (edital, matrícula, dívidas, desocupação e tributos), um agente de margem (parecer de margem, lance teto e estratégia de saída), uma calculadora de margem própria (`tools/margem.py`) com limiares e custos padrão num `tools/parametros-margem.json` (só o usuário muda, e só no JSON), e notas de pesquisa de fundo (plataformas, Caixa, mercado, base jurídica). Se existirem, consultar antes de pesquisar de novo o que já está lá.
- **Sem esses complementos**, a conta de margem desta skill é a dos scripts que vêm com ela (`triagem.py`, que cai nas fórmulas internas quando não acha `tools/margem.py`) e, para um lote só, o `scripts/lance_maximo.py` da skill avaliacao-imoveis.

Rodar os scripts a partir da pasta do projeto de leilão (onde ficam `research_notes/` e `reports/`). Os scripts da skill ficam em `~/.claude/skills/oportunidades-leilao/scripts/` (abaixo, `<scripts>`).

## Passo 0: fechar o recorte

Decidir, com o que o usuário disse ou com suposição marcada em [colchetes]:
- **Onde**: cidade(s) ou região. Se ele disse "Brasil inteiro" ou nada, não varrer o país lote a lote: fazer primeiro o Passo 3 (macro) para escolher 3 a 5 cidades, depois o Passo 1 só nelas.
- **O quê**: tipo, faixa de lance, se aceita ocupado.
- **Quando**: janela de leilões (padrão: próximos 45 dias, mais venda direta, venda online e licitação aberta da Caixa).
- **Capital disponível**: vira `--capital` nos scripts. Regra de bolso: o desembolso total fica perto de 1,25 vez o lance.

Perguntar uma coisa só se faltar algo que muda o resultado (capital, cidade). Caso contrário, seguir.

## Passo 1: varrer os leilões e montar a lista de candidatos

Fontes, URLs e o que cada site deixa fazer: [references/sites-leilao.md](references/sites-leilao.md). Ler antes de começar.

**Navegador.** Lotes se leem no navegador, usando o perfil de navegador de trabalho definido no CLAUDE.md da pasta (selecionar pelo ID do dispositivo antes de abrir aba); se não estiver conectado, abrir esse perfil, esperar e selecionar. Abrir abas novas e fechar no fim. Só leitura: não clicar em "habilitar", "dar lance" ou "enviar proposta", não cadastrar o usuário. Acesso por script (curl, fetch, APIs internas dos portais) é barrado pelos sites e pelo ambiente: não insistir nem contornar. `WebSearch` serve para notícia, agenda de leilão e índice.

**1. Caixa, pela lista oficial.** É o maior vendedor do país. Navegar até `https://venda-imoveis.caixa.gov.br/listaweb/Lista_imoveis_<UF>.csv` (o arquivo cai na pasta de downloads), copiar para `research_notes/<recorte>/` e olhar o panorama:
```bash
python <scripts>/caixa_csv.py research_notes/<recorte>/Lista_imoveis_SP.csv --resumo --cidade "campinas" --tipo apartamento
```
O resumo dá, por modalidade, bairro e logradouro, quantidade, preço e avaliação medianos, área e R$/m².

**2. Régua antes de qualquer comparável.** Rodar `python <scripts>/triagem.py --regua` e comparar com o resumo. Com os portões atuais, ocupado só fecha com lance perto de 13% a 30% do valor de mercado quando o imóvel vale menos de R$ 400 mil, porque desocupação, cartório e o lucro mínimo são valores fixos em reais. Se o preço mediano do recorte está longe do teto da régua, dizer logo ao usuário que o perfil não fecha e gastar o tempo só nos lotes fora do padrão (bairro consolidado, área maior, modalidade com data). Isso poupa o Passo 2 inteiro.

**3. Escolher a amostra.** Quando centenas passam e são quase iguais (apartamento popular de 2 quartos no mesmo punhado de condomínios), não levar tudo: um representante por condomínio, do menor R$/m², mais os fora do padrão.
```bash
python <scripts>/caixa_csv.py research_notes/<recorte>/Lista_imoveis_SP.csv --cidade "campinas" --tipo apartamento --capital 400000 --por-endereco 1 --limite 15 --saida research_notes/<recorte>/candidatos.csv
```
Filtros úteis: `--bairro`, `--endereco`, `--ids`, `--modalidade`, `--area-min`, `--incluir-sfi`. O bairro da lista erra; conferir pelo endereço.

**4. Abrir a ficha de cada candidato** e completar o CSV: nome do condomínio (vai para a coluna `grupo` se a amostra de mercado for dele), modalidade e data, formas de pagamento, regra de despesas. Como ler a ficha sem perder campos está na referência. A Caixa não informa ocupação: fica `?`, tratado como ocupado.

**5. Bancos privados e judiciais.** Agregador para volume (leilaoimovel.com.br, no navegador), site do leiloeiro para confirmar. O edital do leiloeiro é a fonte da verdade para lance, data, débitos e pagamento; todo finalista leva o link original. Registrar no mesmo `candidatos.csv`, com as colunas de [assets/candidatos-modelo.csv](assets/candidatos-modelo.csv).

**6. Filtro de primeira passada** para o que não vem da lista da Caixa: lance mínimo com 30% ou mais de desconto sobre a avaliação, **ou** 2º leilão ainda por vir (no 1º leilão extrajudicial o lance é a avaliação ou mais; a oportunidade está no 2º); área informada; sem ação judicial contra o leilão citada no edital. A avaliação do edital é número do credor: desconto de 50% sobre avaliação inflada pode ser preço de mercado. Só o Passo 2 diz se há oportunidade.

Fechar com 8 a 25 candidatos. Sem área privativa não há conta; se o edital só dá área total, anotar.

## Passo 2: preço de venda comum do bairro

Levantar o que se **pede** por imóvel equivalente. Padrões de URL, extratores de JavaScript prontos e limites da ferramenta: [references/mercado-e-indices.md](references/mercado-e-indices.md), Parte 1.

1. Para cada grupo de lotes (mesmo bairro e perfil, ou mesmo condomínio), abrir a busca do ZAP e do QuintoAndar no navegador, rodar o extrator da referência e gravar o que voltar:
   ```bash
   python <scripts>/comparaveis.py adicionar research_notes/<recorte>/anuncios.csv --grupo "jardim heitor rigon" --portal zap --negocio venda --linhas "145000/44/2/317/Aylton Ri|170000/41/2/330/Aylton Ri"
   ```
   Uma ou duas páginas por grupo bastam (30 a 60 anúncios). Repetir com `--negocio aluguel` para ter a rentabilidade.
2. Calcular:
   ```bash
   python <scripts>/comparaveis.py calcular research_notes/<recorte>/anuncios.csv --candidatos research_notes/<recorte>/candidatos.csv --caixa research_notes/<recorte>/Lista_imoveis_SP.csv
   ```
   O script tira duplicata, anúncio fora de ±20% da área e **lote da Caixa republicado no portal pelo lance mínimo** (acontece muito e derruba a mediana), usa a mediana da rua quando há 6 ou mais anúncios nela e preenche `valor_mercado`, `n_comparaveis`, aluguel e rentabilidade.
3. `valor_mercado` é o **pedido, sem desconto**. A triagem aplica depois o deságio de liquidez e o desconto de negociação. Descontar aqui seria descontar duas vezes.
4. Mesmo condomínio vale mais que o bairro: a mediana do bairro engana quando o prédio é melhor ou pior que a vizinhança. Se houver anúncios do próprio condomínio, usar o nome dele como `grupo`. Com menos de 6 anúncios, declarar confiança baixa.
5. Anotar a liquidez: total de anúncios parecidos no bairro (o título da busca informa). Centenas de unidades iguais vendem devagar.

Lote sem comparável razoável sai do ranking, marcado "sem comparável".

## Passo 3: valorização e crescimento das cidades

Serve para saber se o preço tende a subir ou cair enquanto o imóvel está parado, e para escolher cidades quando o recorte for aberto. Fontes e como ler cada índice: [references/mercado-e-indices.md](references/mercado-e-indices.md), Parte 2.

Por cidade: R$/m² e variação em 12 meses da venda (FipeZAP; IGMI-R onde houver), variação do aluguel e rentabilidade, lançamentos e estoque de novos, um sinal de fundamento (população, renda, obra ou empregador relevante) e a oferta de leilão (saída do `--resumo`). Capitais têm todos os índices; no interior, vários não existem e a referência indica o substituto. Coluna sem dado fica "sem índice para a cidade", não vazia nem estimada.

Classificar em **aquecida**, **estável** ou **em queda**, dizer o critério e o mês de cada número, e usar como peso qualitativo no ranking. Buscar sempre a edição mais recente; os números guardados na referência servem só para checar se um dado novo faz sentido.

## Passo 4: margem e ranking

Preencher antes, por lote: `debitos`, `reforma`, `custo_mensal` e, fora do Rio, `aliquota_itbi` e `emolumentos` da cidade quando souber (referência em [references/custos-riscos.md](references/custos-riscos.md)). Vazio conta como zero e infla a margem; sem informação, estimar e marcar na observação.

```bash
python <scripts>/triagem.py research_notes/<recorte>/candidatos.csv --capital 250000 --saida research_notes/<recorte>/ranking.md --csv-saida research_notes/<recorte>/ranking.csv
```

Se o projeto tiver a calculadora própria `tools/margem.py`, a triagem a usa como motor (os números batem com os do agente de margem do projeto); sem ela, usa as fórmulas internas e avisa no topo do ranking. Entrega lucro e margem nos cenários base e pessimista, o **lance teto** que passa nos quatro portões e o teto "se vago e sem débito", que mostra quanto do corte vem de ocupação e dívida.

Ler com olho crítico:
- Reprovado com teto perto do mínimo (90% ou mais) entra no relatório como "só se sair no mínimo"; teto muito abaixo, sai.
- Aprovado com poucos comparáveis é hipótese, não oportunidade.
- Se nada passa, o relatório diz isso na primeira linha, mostra o que chegou mais perto e o que precisaria ser verdade (vago, sem débito, lance X).

## Passo 5: entregar

Usar [assets/modelo-relatorio.md](assets/modelo-relatorio.md): veredito em 3 a 5 linhas; ranking de até 10 linhas com confiança e link; contexto de mercado por cidade com fonte e mês; riscos de cada finalista; próximos passos datados, com dono (avaliacao-imoveis, análise jurídica do edital, parecer de margem, prazo de habilitação).

Salvar em `reports/oportunidades/<AAAA-MM-DD>-<recorte>.md` (os pareceres por imóvel ficam em `reports/<slug>/`; não misturar), com lista da Caixa, anúncios, candidatos e ranking em `research_notes/<recorte>/`. Informar o caminho completo em destaque. Se houver relatório anterior do mesmo recorte, partir dele e marcar o que entrou, saiu e mudou de preço.

## Regras que não se quebram

- **Fonte e data em todo número.** Dado sem fonte não entra na tabela.
- **Não inventar lote, preço nem índice.** Site que não carregou ou bloqueou é declarado, com o que ficou de fora.
- **Prazos de leilão são curtos.** Habilitação fecha 24 a 72 h antes; venda online tem cronômetro. Sinalizar o que vence em menos de 7 dias.
- **Não dar lance, não cadastrar, não enviar proposta.** A decisão e o clique são do usuário, e nenhum lance sai sem análise jurídica do edital e parecer de margem.
- **Ocupado não é vago**, e desconhecido conta como ocupado.
- **Só site oficial de leiloeiro.** Há clones; conferir o domínio pela referência e não seguir anúncio pago nem WhatsApp.

## Armadilhas já conhecidas

- Avaliação do edital tratada como valor de mercado.
- Área total no lugar da privativa (infla o R$/m² em 15 a 30%).
- Tíquete baixo: custo fixo de desocupação, cartório e lucro mínimo mata a conta mesmo com 50% de desconto.
- Venda Direta da Caixa é o que sobrou de leilões que ninguém quis; desconto alto ali é regra, não sinal.
- Anúncio do portal que é o próprio lote da Caixa.
- Bairro da lista da Caixa errado, e mediana do bairro usada para um prédio que não é típico dele.
- Cidade pequena com "70% de desconto" e sem comparável: liquidez zero.
- Parâmetros do JSON calibrados para o Rio usados sem aviso em outra cidade.
