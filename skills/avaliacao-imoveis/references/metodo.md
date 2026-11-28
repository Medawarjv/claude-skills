# Método: comparativo direto com tratamento por fatores

Versão prática do que a NBR 14653-2 (avaliação de imóveis urbanos) chama de método comparativo direto de dados de mercado com tratamento por fatores. Não é laudo técnico; é a mesma lógica, com a honestidade de dizer quantos dados sustentam o número. O script `scripts/comparaveis.py` aplica tudo isto; esta página explica o porquê de cada fator para que seja possível ajustar quando o caso pedir.

## 1. Unidade de comparação

R$ por m² de **área privativa** (apartamento) ou de área construída e de terreno separadas (casa, quando o terreno pesa). Em terreno puro, R$/m² de terreno. Misturar área total com privativa é o erro mais comum e desloca o resultado em 15 a 30%.

## 2. Fator oferta (anúncio vira fechamento)

Multiplica o preço pedido. Padrão **0,90**. Justificativa: Raio-X FipeZAP 2026 mostra desconto médio de 9% sobre o anunciado em todas as vendas e de 13 a 14% nas que tiveram desconto (dois terços delas).
- 0,85: anúncio com mais de 90 dias, preço acima da mediana da rua, imóvel vago há muito tempo, anunciante que já baixou o preço uma vez.
- 0,95: mercado local claramente vendedor (pouca oferta na rua, visitas em fila), imóvel diferenciado.
- 1,00: só para fechamento real (ITBI, matrícula, proposta aceita). Arrematação também é 1,00, mas entra marcada como piso.

## 3. Fatores de homogeneização (comparável → avaliando)

Cada fator multiplica o R$/m² do comparável para trazê-lo ao padrão do avaliando. Fator maior que 1 significa que o comparável é pior que o avaliando naquele atributo.

| Atributo | Regra prática | Por quê |
|---|---|---|
| Área | `(área_comp / área_aval)^0,25`, limitado a 0,85–1,15 | Unidade maior vale menos por m²; expoente 0,25 é o uso corrente em engenharia de avaliações para diferenças até ~30% |
| Vagas | ±4% do valor por vaga de diferença (ou o preço de vaga avulsa anunciada no prédio, se houver) | Em Zona Sul do Rio e centro expandido de SP uma vaga vale de 3 a 6% do apê |
| Andar | ±0,75% por andar de diferença, teto ±8%; térreo e 1º andar −5% extra; cobertura não compara com tipo | Luz, ruído e vista; prédio sem elevador inverte o sinal acima do 2º andar |
| Vista e sol | ±5 a 10% | Vista livre ou mar vs. fundos ou parede; aplicar só com evidência (foto, planta) |
| Estado | original 1,00; reformado 1,08; ruim 0,90; destruído: subtrair o custo da obra em R$ | Com obra grande, percentual engana: estimar a reforma por m² e tirar do valor |
| Idade e padrão | −0,5% por ano de diferença, teto 15%; retrofit zera | Prédio novo com lazer vs. anos 70 sem elevador não são o mesmo produto |
| Mobília e eletros | tirar 3 a 5% ou o valor declarado | Anúncio "mobiliado" embute coisa que não é imóvel |
| Infra do prédio | ±3 a 8% | Portaria 24h, elevador, lazer, gerador |
| Tempo | corrigir fechamento antigo pela variação do FipeZAP do bairro entre a data e hoje; sem índice de bairro, IPCA | Fechamento de 18 meses atrás em bairro que subiu 10% é outro preço |

Limites: se o produto de todos os fatores de um comparável sair de 0,70–1,30, ele é pouco parecido com o avaliando; manter só se faltar amostra, e dizer isso no relatório.

## 4. Saneamento (tirar o que não é mercado)

Depois de homogeneizar, calcular a média dos R$/m² e descartar o que ficar a mais de **30%** dela; recalcular e repetir uma vez. É o critério prático da norma para tratamento por fatores. Com 8 ou mais dados, o critério de Chauvenet (descartar além de ~2 desvios padrão com n grande) chega a resultado parecido. Anotar cada exclusão com o motivo (duplicado, área errada, permuta, imóvel atípico): o relatório mostra o que saiu.

Coeficiente de variação (desvio padrão / média) acima de 30% depois do saneamento significa amostra heterogênea: ampliar a faixa e dizer por quê.

## 5. Estimativa central e faixa

- Central: **mediana** dos R$/m² saneados × área do avaliando. A mediana resiste a um comparável esquisito que a média não resiste; com 5 a 12 dados isso importa. Mostrar a média ao lado.
- Faixa com 8 ou mais dados: do 1º ao 3º quartil (metade central da amostra).
- Faixa com menos de 8: ±10% ao redor da mediana.
- Teto da faixa em qualquer caso: ±15%, o campo de arbítrio que a norma dá ao avaliador em torno da estimativa.

## 6. Quantos dados sustentam o número

Aproximação dos graus de fundamentação da norma para tratamento por fatores:
- **Fraco**: 3 ou 4 comparáveis. Entregar com faixa de ±15% e pedir mais dados.
- **Razoável**: 5 a 11, com pelo menos 2 fechamentos reais.
- **Bom**: 12 ou mais, com fechamentos reais no mesmo prédio ou rua.
Dizer o grau em uma linha no veredito. O usuário decide melhor sabendo se está em cima de 4 anúncios ou de 12 escrituras.

## 7. Valor de venda rápida

O que fecha em 60 a 90 dias. Regra: o menor entre (piso da faixa) e (valor de mercado × 0,88). Se houver arrematações recentes no bairro, elas são o piso absoluto: venda rápida não cai abaixo do que o leilão pagou, salvo imóvel com problema.

## 8. O que o script faz e o que não faz

`comparaveis.py` aplica fator oferta, área, vagas, andar e estado automaticamente, saneia, e imprime tabela e faixa. Não corrige tempo, vista, idade nem mobília: para esses, preencher a coluna `fator_extra` do CSV com o multiplicador justificado (ex.: 0,95 para vista de fundos) e anotar em `obs`.
