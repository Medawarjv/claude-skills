# Custos, conta de margem e riscos

Explica o que o `scripts/triagem.py` calcula e como preencher as colunas de custo. Se o projeto do usuário tiver uma calculadora de margem própria (`tools/margem.py`, opcional), a triagem **a usa como motor** e lê `tools/parametros-margem.json`. Sem ela, cai em fórmulas internas simplificadas e avisa no topo do ranking. O detalhe jurídico e tributário fica para a análise jurídica do edital (ou para as notas e o agente jurídico do projeto, se houver).

## A conta

| Item | De onde vem | Observação |
|---|---|---|
| Lance | coluna `lance_minimo` | A triagem usa o mínimo e devolve o lance teto |
| Comissão do leiloeiro | JSON (5%) ou coluna `comissao_leiloeiro` | Zero automático em venda direta, venda online e compra direta da Caixa |
| ITBI | JSON (3%, Rio) ou coluna `aliquota_itbi` | Alíquota municipal, 2% a 4%. Informar a da cidade do lote; sem fonte oficial, deixar o padrão e avisar |
| Cartório (escritura, registro, certidões) | Tabela de emolumentos do JSON, **do Rio de Janeiro**, ou coluna `emolumentos` | Cerca de R$ 9 a 10 mil até R$ 560 mil de lance. Em outro estado a tabela é outra: informar se souber, ou tratar como margem de erro |
| Custas e advogado | coluna `custas_advogado` | Judicial pede advogado desde antes do lance (R$ 5 a 15 mil) |
| Débitos herdados | coluna `debitos` | Condomínio e tributos atrasados que ficam com o comprador. Caixa: teto de 10% da avaliação (regra da ficha) |
| Desocupação | coluna `custo_desocupacao`; R$ 20 mil se ocupado e vazio | Só entra se `ocupado` for `sim` ou `?` |
| Reforma | coluna `reforma` | Sem visita, estimar: R$ 300 a 800/m² para pintura e acabamento; muito mais com dano |
| Carregamento | coluna `custo_mensal` × meses | Condomínio + IPTU durante desocupação (6 meses, se ocupado) e venda (6 meses) |
| **Capital empregado** | soma de tudo acima | Denominador da margem; comparado com `--capital` |
| Venda realista | `valor_mercado` × 0,90 × 0,95 | Pedido no bairro, menos deságio de liquidez e desconto de negociação |
| Corretagem e IR | JSON (6%; 15% sobre o ganho) | No custo de aquisição entram lance, comissão, ITBI, cartório e reforma. Desocupação, débitos e carregamento ficam fora, por conservadorismo: pode haver IR mesmo com prejuízo, e a triagem avisa |
| **Lucro e margem** | venda líquida − capital; lucro / capital | Margem sobre o dinheiro empregado |

Cenário pessimista: valor de mercado × 0,85; prazo de venda dobrado; se ocupado, 6 meses a mais e desocupação 50% mais cara; reforma 30% mais cara.

## Os quatro portões

Aprovado só se passar em todos: margem base ≥ 25%; margem pessimista ≥ 10%; lucro base ≥ R$ 30 mil; ROI anual base ≥ custo de capital + prêmio (12% + 8%). Os valores são os do JSON no dia; a triagem imprime os vigentes no topo do ranking.

**Lance teto** é o maior lance que passa nos quatro, arredondado para baixo ao milhar. **Teto se vago e sem débito** é o mesmo cálculo sem desocupação nem dívida: a distância entre os dois mostra o que uma boa notícia sobre ocupação mudaria.
- teto acima do lance mínimo: há espaço para disputa até o teto;
- teto entre 90% e 100% do mínimo: "só se sair no mínimo"; mandar para a avaliacao-imoveis refinar o valor;
- teto muito abaixo, ou "não fecha": descartar.

## Régua de bolso (rodar `triagem.py --regua` para os valores do dia)

Com os parâmetros de 09/11/2026, lance teto por valor de mercado (o que se pede no bairro):

| Valor de mercado | Vago, sem reforma nem débito | Vago, reforma 5% e condomínio | Ocupado, reforma 5%, débito 5%, condomínio |
|---|---|---|---|
| R$ 100 mil | R$ 33 mil (33%) | R$ 27 mil (27%) | não fecha |
| R$ 150 mil | R$ 70 mil (47%) | R$ 61 mil (41%) | R$ 19 mil (13%) |
| R$ 200 mil | R$ 104 mil (52%) | R$ 87 mil (44%) | R$ 39 mil (20%) |
| R$ 300 mil | R$ 161 mil (54%) | R$ 135 mil (45%) | R$ 80 mil (27%) |
| R$ 500 mil | R$ 274 mil (55%) | R$ 231 mil (46%) | R$ 160 mil (32%) |
| R$ 1 milhão | R$ 557 mil (56%) | R$ 471 mil (47%) | R$ 361 mil (36%) |

Leitura: em percentual a régua só estabiliza acima de uns R$ 400 mil. Abaixo disso, custos fixos em reais (desocupação, cartório, lucro mínimo de R$ 30 mil) derrubam o teto. Foi o que aconteceu no teste de Ribeirão Preto: 251 apartamentos da Caixa com 40% de desconto sobre a avaliação, valor de mercado de R$ 130 a 240 mil, nenhum fechou. Usar a régua logo depois do `--resumo` da lista da Caixa, antes de coletar anúncios.

## Riscos que a triagem precisa marcar (a análise jurídica aprofunda)

**Extrajudicial (alienação fiduciária, Lei 9.514/1997 com a Lei 14.711/2023)**
- 1º leilão pela avaliação ou mais; 2º, até 15 dias depois, pela dívida, e o credor pode aceitar a partir de metade da avaliação.
- O devedor pode recomprar pelo valor da dívida até a data do 2º leilão: o lote pode sumir na véspera.
- Posse por reintegração, com liminar e 60 dias para desocupar; na prática, de alguns meses a mais de um ano. Custos do arrematante.

**Judicial (CPC, arts. 879 a 903)**
- 2ª praça a partir de 50% da avaliação; abaixo é preço vil.
- Mais risco de recurso e anulação; posse pedida no próprio processo.
- Tributos anteriores tendem a não passar ao arrematante; condomínio pode passar, conforme o edital.

**Caixa**
- Ocupação não informada; sem visita; desocupação por conta do comprador.
- Venda Direta é o resíduo de leilões sem lance: checar por que ninguém quis.
- Financiamento e FGTS só em parte dos imóveis; prazo curto para pagar; venda online com cronômetro.

**Do imóvel**
- Matrícula com penhora, usufruto, indisponibilidade ou fração ideal.
- Condomínio caro em relação ao valor: afasta comprador e corrói a margem no carregamento.
- Dívidas de consumo e estado de conservação desconhecidos.

Cada ponto vira uma linha em "Riscos específicos" do relatório e um próximo passo com dono.
