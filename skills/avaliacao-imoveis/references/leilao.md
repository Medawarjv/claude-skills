# Do valor de venda ao lance máximo

Em leilão a pergunta não é "quanto vale", é "até quanto posso dar e ainda sair com a margem que quero depois de tudo". A conta parte do **valor de venda rápida** (não do valor de mercado: quem arremata para girar não espera 12 meses) e desce até o lance.

## Custos a listar, com o que costuma valer (2026; confirmar no edital e na tabela do estado)

**Na compra**
- Comissão do leiloeiro: 5% do lance, paga à parte.
- ITBI: 3% no Rio e em São Paulo (varia de 2 a 3% em outras cidades), sobre o maior entre lance e base municipal.
- Escritura e registro: 1 a 1,5% (tabela de custas do estado; carta de arrematação judicial tem custo próprio).
- Débitos de condomínio: em leilão judicial o CPC (art. 908) manda sub-rogar no preço, mas muitos editais e a prática do condomínio cobram do arrematante; em extrajudicial (Caixa, bancos) o edital diz quem paga. Nos editais da Caixa de 2026 a regra mais comum é: o arrematante paga o condomínio atrasado até 10% da avaliação e a Caixa paga o excedente (conferir no item de débitos do edital do lote). Somar também as cotas que vencerem até a posse. Ler o edital e pedir o extrato ao síndico antes do lance. Em prédio antigo no Rio, perguntar por cota extra ou obra aprovada (fachada, elevador, autovistoria da Lei 6.400).
- IPTU atrasado: idem, conferir no edital e na prefeitura.
- Advogado: R$ 5 a 15 mil para análise do edital, matrícula, processo e eventual imissão na posse.

**Entre a compra e a venda**
- Desocupação: acordo com o ocupante (R$ 5 a 30 mil, ou meses de carência) ou ação de imissão na posse (6 a 18 meses). Ocupado por família com criança ou idoso leva mais tempo.
- Carregamento: condomínio + IPTU + luz mínima × meses até vender. Prazo realista: 3 meses se vago e em ordem, 9 a 18 se ocupado ou com obra.
- Reforma: estimar por m² conforme o estado (pintura e reparos leves; reforma de banheiro e cozinha; obra geral). Pedir orçamento quando o imóvel for visitável.
- Custo do capital: a taxa que o dinheiro renderia parado (CDI vigente; consultar, não decorar) × meses. É custo mesmo quando o dinheiro é próprio.

**Na venda**
- Corretagem: 5 a 6%.
- Imposto de renda sobre ganho de capital: 15% para pessoa física sobre (preço de venda menos custo de aquisição com os custos capitalizáveis); regras de isenção e de PJ mudam a conta, perguntar como o usuário vai estruturar.

## Fórmula

Com `R` = venda rápida × (1 − corretagem), `p` = soma dos percentuais sobre o lance (leiloeiro + ITBI + registro), `F` = custos fixos em R$ (débitos, desocupação, reforma, advogado, carregamento), `t` = custo do capital ao mês, `m` = meses, `mg` = margem desejada sobre o capital empregado, `ir` = 15%:

```
capital empregado    C = L × (1 + p) + F
lucro líquido        (R − C) × (1 − ir) − C × t × m  ≥  mg × C
capital máximo       C_max = R × (1 − ir) / (1 − ir + t × m + mg)
lance máximo         L_max = (C_max − F) / (1 + p)
```

**Se o projeto do usuário tiver uma calculadora de margem própria** (opcional; por exemplo, cenário base e pessimista, portões de aprovação e comparação venda × aluguel × Airbnb por TIR, com limiares num `parametros-margem.json`, como margem mínima 25% no cenário base e 10% no pessimista e lucro mínimo R$ 30 mil), usar o valor de mercado desta skill como entrada dela, com o resumo da tabela de comparáveis como fonte, e zerar o desconto de negociação na venda (o fator oferta já fez esse papel).

**Sem calculadora própria**, o script desta skill faz a conta e aceita, opcionalmente, um JSON de parâmetros:

```
python scripts/lance_maximo.py --venda-rapida 1050000 --meses 9 \
  --debitos 18000 --desocupacao 15000 --reforma 60000 --advogado 8000 --custo-mensal 1800 \
  [--parametros "<seu projeto>/parametros-margem.json"]
```

Sem margem dita pelo usuário nem JSON, usar 20% e marcar como premissa. Comparar o `L_max` com o lance mínimo do edital: se o mínimo já passa do máximo, o leilão não serve nesse preço, por mais bonito que o desconto do laudo pareça.

## Cheque final antes de recomendar lance

1. O valor de venda rápida veio de fechamento real (Nível A) ou só de anúncio ajustado? Se só anúncio, cortar mais 5% do lance máximo por segurança e dizer.
2. Há arrematações recentes no bairro? O lance máximo não deveria passar muito do que outros arrematantes pagaram por imóvel parecido.
3. O edital tem ocupante, dívida, ação em curso, averbação pendente? Cada um vira custo ou prazo na tabela acima, não um "cuidado" no fim do texto.
