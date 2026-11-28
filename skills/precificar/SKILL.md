---
name: precificar
description: "Método para definir, revisar ou testar preço de produto, prato, diária, evento ou serviço: piso por custo e deduções, âncora de mercado e percentil da busca real, papel do item, degraus, conta de empate de volume e teste. Use quando o usuário falar em preço, quanto cobrar, caro, barato, margem, diária, cardápio, subir ou baixar preço. Se a pasta tiver uma skill de preço própria, use a de lá."
---

# Precificar

Junta o que funcionou em dois tipos de negócio: uma máquina de vending (piso por custo de reposição, papel do SKU, degraus, empate de volume, teste A/B) e um apartamento no Airbnb (preço por percentil da busca real, fase de entrada, só aplicar com OK). **Se a pasta tiver uma skill de preço própria, ela continua valendo lá**; esta é o método para os outros casos: cardápio de restaurante, diárias e eventos de um espaço, gestão de Airbnb para terceiros, serviços.

Objetivo: **lucro em R$ por unidade de capacidade por período** (por canaleta por dia, por noite disponível, por mesa por turno), não margem % nem volume isolados.

## 1. Entradas (sem elas a sugestão sai marcada "provisória")
| Entrada | Regra |
|---|---|
| **Custo real de reposição** | O que vai ser pago na próxima compra ou noite, não o custo-alvo da lista nem um lote bonificado que não se repete. Em prato: ficha técnica com rendimento e perda. Em diária: limpeza, lavanderia, consumo, desgaste. |
| **Deduções sobre o preço** | Imposto (Simples), taxa de cartão ou PIX, comissão da plataforma (Airbnb: 18% medido, não 16%), royalty, perdas. Somar tudo em % do preço. |
| **Âncora de mercado** | O que o cliente vê na hora de decidir: concorrente na mesma plataforma, cardápio do vizinho, busca real da plataforma no mesmo filtro. Número com foto, print ou link; sem isso, "âncora não confirmada". |
| **Volume ou ocupação** | Dado do próprio sistema (VMpay, Airbnb, PDV). Decisão de corte ou teste só com 7+ dias de dado. |

Toda entrada leva fonte e data e é marcada **confirmada** ou **estimada**.

## 2. Piso
`preço_mín = custo ÷ (1 − deduções − m)`, com `m` = margem de contribuição-alvo do negócio (vending: 40%, o que dá custo ÷ 0,465).
- Item de tráfego pode ter m menor, se a âncora obrigar e o usuário aprovar.
- Se o mercado fica abaixo do piso, **o problema é o custo, o fornecedor ou o item**, não o preço. Buscar custo menor ou tirar o item.
- **Margem vem antes da paridade** com o concorrente.
- Montar uma tabela de bolso (custo máximo para cada preço) quando houver muitos itens.

## 3. Posição contra o mercado
**Produto e prato:** pelo papel do item.
| Papel | Regra |
|---|---|
| Tráfego ou comparável (o cliente compara) | Paridade com o concorrente direto. |
| Impulso comparável | Paridade, ou um degrau acima se o giro aguentar no teste. |
| Exclusivo (o concorrente não tem) | Preço pelo valor: varejo ao redor × multiplicador de conveniência. Nunca "análogo para baixo"; é onde mais se deixa dinheiro na mesa. |
| Premium ou funcional | Testar o degrau de cima antes do de baixo. |

**Diária e serviço com busca na plataforma:** pelo percentil.
- Medir o percentil do preço total na **busca real** (mesmo filtro, mesmas datas, com as opções que o cliente vê), não a faixa "anúncios parecidos" do painel, que superestima.
- Medir para as lotações que importam (Airbnb: 2 e 4 hóspedes).
- Fase de entrada (sem avaliações, meta de selo): alvo baixo, perto do percentil 20. Depois: meio-termo, perto do percentil 65. Preferir meio-termo a cortar até a mediana.
- Data de pico ou com pouca oferta (feriado, Réveillon, evento): re-medir perto da data; a oferta some e o percentil muda rápido.
- Não mexer em data com consulta ou pré-aprovação pendente.

## 4. Degraus
Saltos pequenos e legíveis: R$ 0,50 no varejo de até R$ 20; R$ 1 a R$ 5 em prato; múltiplos de R$ 10 a R$ 50 em diária. Preço quebrado (7,90) é um teste, não um padrão.

## 5. Vale a pena subir? (conta obrigatória antes de sugerir)
Queda de volume que ainda empata o lucro: `queda_máx = Δp ÷ (margem_atual_R$ + Δp)`.
Ex.: margem de R$ 2,10 e +R$ 0,50 → empata se perder até 0,50 ÷ 2,60 = 19% das vendas. Mostrar sempre esse número ao lado da sugestão, e dizer se a perda é plausível (comparável com concorrente ao lado: plausível; exclusivo: improvável).

Para baixar: o inverso, quanto o volume precisa subir para empatar.

## 6. Teste
- Um grupo de itens ou um intervalo de datas por vez, 7 a 14 dias, comparando com o mesmo dia da semana anterior.
- Medir **R$ de margem por período**, não só unidades.
- Subiu a margem: fica. Caiu mais que o empate do passo 5: volta.
- Registrar cada teste com data de início e fim, motivo e resultado, no lugar onde o projeto guarda o histórico de preços.

## 7. Vieses (usar um por teste, nunca para tapar um mix ruim)
Ancoragem (um item caro e visível faz o resto parecer normal), item isca com margem positiva, clareza do preço antes de qualquer truque, dígito da esquerda (7,90), efeito chamariz (escada de 3 opções, a do meio é o alvo), excesso de escolha (evidência mista), posição fixa para itens de hábito, altura dos olhos.

## 8. Saída padrão
Tabela: item ou datas | papel ou percentil atual | preço atual | custo (fonte, data) | margem R$ após deduções | piso | âncora | proposta | empate de volume. Cada entrada marcada como confirmada ou estimada. Uma recomendação forte, com prós e contras.

**Nada é aplicado sem o OK do usuário.** Depois de aplicado: conferir no sistema que o preço novo entrou e registrar a mudança no histórico do projeto.
