# Padrões visuais

Vêm de um estudo de um slide mestre de consultoria (128 slides), de apresentações reais e de regras de design de sites aprovados. É o visual padrão desta skill.

## Identidade
- Azul `#27467C`, azul-escuro `#102747`, dourado `#C89864` (texto: `#A67C4A`), tinta `#33373C`, cinza `#6F757C`, filete `#D9DDE3`, fundo de caixa `#F3F5F8`. Verde `#4E9A6E` e vermelho `#BF5A4E` só em traços.
- Títulos em Playfair Display, corpo em Barlow, com algarismos alinhados (`lining-nums`).
- Barra dourada vertical ao lado do título e de blocos que pedem atenção.
- Rodapé: nome à esquerda, número da página à direita.
- Outro cliente ou marca: troque o `:root`, mantenha a estrutura.

## O que os slides bons têm em comum
Uma mensagem por página; pouco texto corrido; a mesma grade do começo ao fim; cor com função; forma que carrega sentido (seta é sequência, linha do tempo é prazo, duas colunas é comparação); rótulo curto antes do detalhe.

## Que componente usar

| O que a página precisa mostrar | Componente (classe) |
|---|---|
| 3 ou 4 números que o leitor guarda | números entre filetes (`.fatos`; no celular `.num`) |
| Antes × depois, hoje × proposto | tabela leve (`table`) ou duas colunas |
| Método em 3 a 5 passos | setas de processo (`.setas` + `.passo-lista`) |
| Causas, regras, princípios | rótulo à esquerda, explicação à direita (`.linha-regra`) |
| Três blocos paralelos | colunas com barra dourada (`.tres`) |
| Quando, quem, peso de um item | faixa de fatos (`.cockpit`) |
| Onde o leitor está no método | trilha de etapas (`.trilha`) |
| O que a página quer dizer | faixa escura no pé (`.conclusao`) |
| Evolução no tempo | barras em CSS (`.barras`), valores dentro, no máximo uma linha de referência pontilhada em traços retangulares, sem rótulos |
| Calendário | tabela com células preenchidas, ou só os meses dentro de cada passo se isso já bastar |

Outros do estudo, úteis em slides: agenda com o item atual em destaque; painel escuro com 3 mensagens ao lado da evidência; tabela de indicadores (indicador, meta, quem, de quanto em quanto tempo); tabela de opções (ponto forte, ponto fraco); marcação do que existe e do que falta.

## Não usar
Infográfico colorido, degradê, 3D, foto de banco de fundo, diagrama com mais de 6 elementos, texto abaixo de 7 pt (em slide projetado, abaixo de 12 pt), pílulas, etiquetas de urgência, emoji, travessão.

## Quando a página estoura
Corte texto primeiro; depois encurte células; depois divida a página. Reduzir fonte é o último recurso.
