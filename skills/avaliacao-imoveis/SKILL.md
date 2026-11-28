---
name: avaliacao-imoveis
description: "Estima o preço realista de venda de um imóvel no Brasil a partir do que de fato fechou na região (ITBI, matrículas, arrematações, fechamentos confirmados por corretor), e só depois de anúncios com desconto de negociação. Entrega valor de mercado, valor de venda rápida e, em leilão, o lance máximo. Use sempre que o usuário perguntar \"quanto vale\", \"quanto consigo vender\", \"qual o preço justo\", \"esse lance compensa\", \"qual a margem desse leilão\", \"avalia esse apê/casa/terreno\", pedir comparáveis ou preço por m², ou colar um edital/anúncio e pedir opinião sobre o preço, mesmo sem dizer \"avaliação\"."
argument-hint: "[imóvel e contexto: endereço, m², quartos, vagas, edital ou anúncio]"
---

# Avaliação de imóveis

Pedido: $ARGUMENTS

Responder em pt-BR, direto. O produto é **uma faixa de preço de venda defensável**, ancorada em transações concluídas, não em anúncios. Anúncio é pedido; o que importa é o que fechou.

## Por que isso existe

O usuário compra em leilão e vende depois. O erro que quebra a conta é avaliar pelo preço anunciado: no Brasil, 65 a 67% das vendas fecham com desconto, a média geral é de 9% abaixo do anúncio e, nas que têm desconto, 13 a 14% (Raio-X FipeZAP, 1º e 2º tri 2026). Um apê "de R$ 1,2 mi" no ZAP costuma ser um apê de R$ 1,05 a 1,1 mi na escritura. Laudo de edital (Caixa, banco) também não é mercado: é referência do credor, muitas vezes velha ou otimista. A skill força o caminho inverso: primeiro o que fechou, depois o que se pede, e por último as referências oficiais.

## Como se encaixa com o resto

- **oportunidades-leilao** garimpa centenas de lotes e entrega finalistas com margem aproximada (valor de mercado por anúncio × 0,90). Esta skill é a avaliação fina de **um** imóvel escolhido: busca fechamento real e homogeneíza comparáveis. Não refazer o garimpo aqui.
- Se o usuário tiver, no projeto dele, uma calculadora de margem própria (por exemplo, um `margem.py` com limiares num `parametros-margem.json` e um agente que dá o parecer de margem), ela é um complemento opcional: o **valor de mercado** desta skill entra nela como valor de mercado por comparáveis, com o resumo da tabela de comparáveis como fonte. Como o fator oferta já tirou o desconto de negociação, zerar o desconto de negociação na venda nessa calculadora e manter só o deságio de liquidez. Sem calculadora própria, a conta de lance e margem é a do `scripts/lance_maximo.py` desta skill.

## Passo 1: definir o imóvel avaliando

Fechar a ficha antes de buscar qualquer número. Sem área privativa certa, nenhum R$/m² serve.
- Tipo, endereço completo, bairro/zona, condomínio ou prédio.
- Área **privativa** (não total; em casa, área construída e terreno separados), quartos/suítes, vagas, andar, vista/sol, idade do prédio, padrão, estado (original, reformado, destruído).
- Situação: ocupado ou vago; débitos de condomínio e IPTU; matrícula (nº e RI) se houver.
- Objetivo: vender em prazo normal, vender rápido, ou decidir lance de leilão. Isso muda o valor que se entrega.

Se faltar um dado que muda o resultado (área, vagas, estado), perguntar numa pergunta só, ou seguir com suposição marcada em [colchetes].

## Passo 2: coletar evidência, na ordem de força

Buscar nos três níveis, nessa ordem, e registrar cada comparável com a fonte. Caminhos detalhados por cidade em [references/fontes.md](references/fontes.md); ler antes de começar a buscar.

**Nível A, fechamento real (manda no resultado):**
1. **ITBI aberto**: São Paulo capital (planilha mensal da Fazenda, com endereço, área, valor declarado e data), Porto Alegre (Imobindex), Recife (dados.recife). Filtrar pelo logradouro ou bairro, área ±20%, últimos 12 meses.
2. **Matrículas de unidades vizinhas**: no mesmo prédio as matrículas são quase sempre sequenciais. A visualização pelo RI Digital (ONR) custa pouco e mostra o valor da última compra e venda registrada, com data. Uma ou duas vizinhas recentes valem mais que vinte anúncios.
3. **Arrematações concluídas** no bairro (lotes encerrados de Zukerman, Mega, Sold, Frazão, Caixa). É fechamento, mas de leilão: usar como piso, não como mercado.
4. **Fechamento confirmado por corretor** ("o 302 saiu por X em agosto") ou proposta real recebida ou feita que o usuário conheça. Anotar quem disse e quando.
5. **Anúncio que sumiu** com preço final conhecido (saiu do portal depois de baixar o preço): indício de fechamento perto do último pedido.

**Nível B, anúncio ajustado (preenche a amostra):** ZAP, VivaReal, QuintoAndar, OLX, Imovelweb, Loft. Puxar pela API dos portais quando o navegador estiver disponível (ver [references/fontes.md](references/fontes.md)) ou pela busca. Deduplicar por rua + m² + preço. Aplicar **fator oferta** antes de comparar: 0,90 como padrão; 0,85 se o anúncio tem mais de 90 dias ou está acima da mediana da rua; 0,95 só se o mercado local estiver claramente vendedor (pouca oferta, muita procura). Anúncio nunca entra na conta sem esse ajuste.

**Nível C, referências (só para checar a sanidade):** valor venal de referência do ITBI (SP), valor venal do IPTU (piso, costuma estar bem abaixo), laudo do edital, FipeZAP do bairro (índice de anúncio), pesquisas CRECI. Se o resultado dos níveis A e B ficar muito longe dessas referências, investigar antes de entregar.

Quando o anúncio não informa vaga, andar ou número do prédio (comum no QuintoAndar), deixar a coluna vazia em vez de chutar: o script não aplica fator a campo vazio. Chutar "sem vaga" infla o comparável em 4%.

Mínimo aceitável: 5 comparáveis homogeneizados, pelo menos 2 do Nível A. Ideal: 12. Com menos de 5, entregar mesmo assim, mas dizer que a faixa é larga e por quê.

## Passo 3: homogeneizar, sanear e calcular

Método comparativo direto com tratamento por fatores, no espírito da NBR 14653-2. Tabelas de fatores e justificativas em [references/metodo.md](references/metodo.md).

1. Converter tudo para **R$/m² privativo** já com fator oferta aplicado.
2. Ajustar para o avaliando: área (unidade maior vale menos por m²), vagas, andar e vista, estado de conservação, idade, mobília (tirar), tempo (corrigir fechamentos antigos pelo FipeZAP do bairro ou IPCA, o que for mais defensável).
3. **Sanear**: descartar comparáveis cujo R$/m² homogeneizado fique a mais de 30% da média, e repetir uma vez. Anotar o que saiu e por quê.
4. Estimativa central = **mediana** dos R$/m² saneados (mais robusta que a média com amostras pequenas) × área do avaliando. Mostrar a média também.
5. Faixa: usar o intervalo entre o 1º e o 3º quartil quando houver 8 ou mais dados; com menos, ±10% ao redor da mediana, nunca mais de ±15% (campo de arbítrio da norma).
6. Fazer a conta no script, não de cabeça: `python scripts/comparaveis.py comparaveis.csv --area 85 --vagas 1 --andar 4 --estado original --excluir "<rua nº ap do avaliando>"`. Ele aplica fator oferta, homogeneiza, saneia, tira o anúncio do próprio imóvel, avisa fechamento com mais de 12 meses sem correção e imprime a tabela e a faixa. O formato do CSV está em [assets/comparaveis-modelo.csv](assets/comparaveis-modelo.csv). Quando o script avisar data antiga, corrigir pelo FipeZAP do bairro na coluna `fator_extra` e rodar de novo, ou tirar a linha.

## Passo 4: entregar três números, não um

- **Valor de mercado**: o que fecha em prazo normal (6 a 12 meses de anúncio bem feito). É a estimativa central.
- **Valor de venda rápida**: o que fecha em 60 a 90 dias, para quem precisa girar capital. Em geral 10 a 15% abaixo do mercado; usar o piso da faixa ou o maior desconto observado entre os fechamentos.
- **Se for leilão, lance máximo**: valor de venda rápida menos todos os custos e a margem pedida. Rodar `scripts/lance_maximo.py` (ou a calculadora própria do projeto, se houver; ver "Como se encaixa"). Fórmula, lista de custos e exemplo em [references/leilao.md](references/leilao.md). Sem margem explícita do usuário nem JSON de parâmetros, usar 20% sobre o capital empregado e dizer que assumiu isso.

Mostrar sempre como o anúncio médio se compara ao fechamento: "pedem R$ X, fecham perto de R$ Y". É esse o número que ele precisa internalizar.

## Formato da entrega

Usar o modelo [assets/modelo-relatorio.md](assets/modelo-relatorio.md). Em resumo:
1. Veredito em 3 linhas: valor de mercado, venda rápida, lance máximo (se leilão), e o grau de confiança (quantos comparáveis, quantos de fechamento real).
2. Tabela de comparáveis com fonte, data, área, preço, R$/m² bruto, fatores, R$/m² ajustado, e se entrou ou saiu no saneamento.
3. Premissas e o que faria o número mudar (um dado faltando, uma vaga a menos, estado real do imóvel).
4. Próximo passo concreto (ex.: "pedir visualização das matrículas 100201 a 100205 no RI do imóvel").

Salvar o relatório e o CSV dos comparáveis na pasta do projeto em que estiver (`avaliacoes/<imovel>-<AAAA-MM-DD>.md` e `.csv`) e informar o caminho completo em destaque. Se já houver avaliação anterior do mesmo imóvel, partir dela e marcar o que mudou.

## Armadilhas que já custaram dinheiro

- Anúncio do próprio imóvel entrando como comparável: ele é a pergunta, não a resposta.
- Área total no lugar da privativa (vagas e áreas comuns inflam 15 a 30%).
- Comparar prédio novo com retrofit; comparar frente de rua com fundos sem ajuste.
- Anúncio com mobília, "aceita permuta" ou "preço para venda rápida": marcar e ajustar.
- Laudo do edital como se fosse mercado. Em leilão o desconto médio de arrematação é de 37% sobre a avaliação oficial (Abraim): a avaliação não é o que o mercado paga.
- Valor declarado no ITBI abaixo do preço real (escritura "por baixo"): comparar o declarado com o valor venal de referência; se bater exatamente no mínimo legal, desconfiar.
- Misturar prazos: fechamento de 2024 em bairro que subiu 10% precisa de correção, não de cópia.
- Ocupado e vago não valem o mesmo para quem compra em leilão; o valor de mercado é do imóvel vago e entregue.
