# Onde estão os lotes: sites de leilão e como navegar

Atualizado em 09/11/2026. Base: buscas de novembro/2026 e notas de pesquisa de 07/11/2026 sobre plataformas e Caixa. URLs marcadas **[conferir]** não foram abertas: confirmar com uma busca antes de citar. Quando um site mudar de comportamento, anotar aqui com a data.

## Sumário
1. Regra geral de acesso
2. Caixa (lista oficial em CSV, portal e modalidades)
3. Agregadores
4. Bancos privados e seus canais
5. Leiloeiros
6. Leilão judicial
7. Sites falsos
8. Checklist por lote

## 1. Regra geral de acesso

- Lotes se leem no **navegador**, no perfil de navegador de trabalho definido no CLAUDE.md da pasta (selecionar pelo ID do dispositivo antes de abrir aba). `WebFetch`, curl e afins são redirecionados ou bloqueados pela Caixa e pelos agregadores; não tentar contornar bloqueio de robô. Se um site não abrir nem no navegador, declarar no relatório.
- Dentro do Chrome, ler com `javascript_tool` e `document.body.innerText` (o `get_page_text` perde blocos em páginas longas). A saída é cortada perto de 1.000 caracteres e bloqueada se parecer conter query string: devolver trechos curtos, trocar `R$` por `RS` e tirar `=`, `&` e `?`. Mais detalhes e extratores prontos em `mercado-e-indices.md`.
- Só leitura: não clicar em "habilitar", "dar lance", "enviar proposta"; não cadastrar o usuário (cadastro pede CPF, documentos e às vezes caução). Anotar o prazo de habilitação no relatório.
- Edital costuma ser PDF. O que importa nele: lance mínimo do 1º e do 2º leilão, data e hora, débitos e quem paga, forma de pagamento, comissão, ações judiciais citadas, prazo para pagar (extrajudicial costuma dar 24 a 48 h para a comissão e poucos dias para o total).

## 2. Caixa (maior vendedor do país; o Arremata.ai estima 8 em cada 10 imóveis de leilão)

**Lista oficial por estado (melhor ponto de partida).** `https://venda-imoveis.caixa.gov.br/listaweb/Lista_imoveis_<UF>.csv`. Basta um `navigate` até a URL: o arquivo cai na pasta de downloads e a aba fica em branco. Atualizada em dias úteis (o arquivo baixado na segunda 09/11/2026 de madrugada ainda era o de sexta); conferir a data de geração que o script mostra. Latin-1, separador `;`, colunas: Nº do imóvel, UF, Cidade, Bairro, Endereço, Preço, Valor de avaliação, Desconto, Financiamento, Descrição (tipo, áreas, quartos, vagas), Modalidade de venda, Link. Processar com `scripts/caixa_csv.py`: `--resumo` para o panorama por modalidade, bairro e logradouro; filtros (`--cidade`, `--bairro`, `--endereco`, `--ids`, `--tipo`, `--modalidade`, `--capital`, `--por-endereco`) para gerar candidatos. Limitações da lista: **não traz ocupação nem FGTS**; o bairro erra com frequência (conferir pelo endereço); no Leilão SFI o preço é o do 1º leilão, igual ou até acima da avaliação (em Ribeirão Preto, 73 de 123 estavam acima), e o valor do 2º leilão só está no edital.

**Portal.** `venda-imoveis.caixa.gov.br` (busca por UF, cidade e modalidade; não filtra por bairro; sem API). Ficha do imóvel em `sistema/detalhe-imovel.asp?hdnimovel=<número de 13 dígitos>`. A ocupação não é exibida (nenhuma ficha testada menciona); a Caixa vende no estado em que está, não desocupa e não mostra por dentro. Historicamente a grande maioria está ocupada: tratar como ocupado até prova em contrário.

**Como ler a ficha.** Abrir no navegador e rodar, em duas chamadas (a saída é cortada em cerca de 1.000 caracteres):
```js
document.body.innerText.replace(/\n\s*\n+/g,'\n').replace(/R\$/g,'RS').slice(0,950)
```
```js
(() => { const t=document.body.innerText.replace(/\n\s*\n+/g,'\n'); const i=t.indexOf('Área privativa'); const j=t.indexOf('FORMAS DE PAGAMENTO'); const k=t.indexOf('Baixar edital'); return (t.slice(i, j)+' ///PAG: '+t.slice(j,j+260)+' /// '+t.slice(k-10,k+160)).replace(/R\$/g,'RS').replace(/\n/g,' | ').slice(0,950); })()
```
O que tirar de lá para o CSV de candidatos:
- **Nome do condomínio** (título da ficha): vira o `grupo` para buscar anúncios do próprio prédio.
- **Modalidade, edital, leiloeiro e data**: aparecem como `Licitação Aberta | Edital: 0041/0326 | ... | Data da Licitação Aberta - 23/11/2026 - 10h00`. Na Venda Online há só um cronômetro ("Tempo restante: 02 dias 16 horas"); calcular a data de encerramento a partir dele. Venda Direta não tem data.
- **Formas de pagamento**: recursos próprios, FGTS, financiamento.
- **Regra de despesas** (igual nas 9 fichas testadas em 09/11/2026): condomínio atrasado fica com o comprador **até o limite de 10% do valor de avaliação**; tributos ficam com o comprador quando o débito é inferior a 10% da avaliação. Isso dá um teto objetivo para a coluna `debitos` quando o valor real não é conhecido: 10% da avaliação, marcado como estimativa.
- **Matrícula, ofício e CEP**, e o link "Baixar matrícula" e "Baixar edital e anexos" (são downloads; baixar só dos finalistas, para a análise jurídica).
Em Venda Direta e Venda Online não há edital por lote na lista: o link do relatório é o da ficha.

**Modalidades** (nomes do filtro; proporção no CSV de 06/11/2026, 16 UFs, 21 mil imóveis):

| Modalidade | Como funciona | Onde dar lance | Comissão | Peso e desconto |
|---|---|---|---|---|
| Leilão SFI, Edital Único | Retomados por alienação fiduciária. 1º leilão pela avaliação; 2º, até 15 dias depois, pela dívida ou a partir de cerca de 60% da avaliação | Site do leiloeiro credenciado indicado no edital | 5% | 25% do estoque; no CSV aparece com desconto zero (preço do 1º leilão) |
| Licitação Aberta | Propostas, maior vence | Site do leiloeiro | 5% | 8%; desconto mediano 40% |
| Venda Online | Disputa com cronômetro no site da Caixa; proposta nos últimos 5 min estende 5 min | Portal da Caixa | Sem leiloeiro | 9%; desconto mediano 45% |
| Venda Direta Online (Compra Direta) | Primeiro que oferecer o mínimo leva | Portal da Caixa | Sem leiloeiro | 57%; desconto mediano 45%, preço mediano R$ 80 mil |
| Exercício de Direito de Preferência | Janela do antigo devedor | — | — | Não é para terceiros |

Onde está o estoque: RJ (8,7 mil), GO (3,4 mil), SP (3,1 mil; capital 619, Ribeirão Preto 408, Bauru 170), PE, RS, MG, BA. Financiamento aceito em cerca de 11% da Venda Direta e menos de 1% do SFI. Em SP metade do estoque é SFI, por isso só um quarto mostra desconto de 40% ou mais no CSV: olhar a data do 2º leilão.

Agenda de leilões SFI e editais: página de editais da Caixa e `leilaoimovel.com.br/editais-caixa` (uma página por edital, com todos os lotes).

## 3. Agregadores (volume e filtro por cidade)

| Site | O que tem | Observação |
|---|---|---|
| leilaoimovel.com.br | Judicial, extrajudicial e venda direta de cerca de 500 leiloeiros e bancos; página por edital da Caixa; filtros por estado, cidade, tipo, modalidade, parcelamento e FGTS; alertas gratuitos | 403 para fetch (09/11/2026). Navegador. Anotar sempre o leiloeiro de origem |
| arremata.ai (`/buscar`, `/cobertura`) | Agregador com análise por IA, aviso de ocupação e "só os que compensam"; créditos pagos para análise | Bom para cruzar cobertura |
| spyleiloes.com.br | Mapa por estado e cidade (`/imoveis-leilao/sp`, `/BA/Itabuna`), alertas por WhatsApp | Segunda fonte para cidades médias |
| Deu Lance | Feed por filtro, inscrição gratuita | **[conferir URL]** |
| imovelweb.com.br/imoveis-leilao.html | Seção de leilão do portal (variantes `apartamentos-leilao`, `terrenos-leilao`, `comerciais-leilao`) | Cobertura parcial |

## 4. Bancos privados: três canais

1. **Leiloeiros parceiros** (pregão com data): Santander com Zuk, Biasi, Mega e Sold; Itaú com Zuk, Biasi e Frazão (página `itau.com.br/leiloes-imoveis`); Bradesco com Mega, Pestana e vitrine própria; Banco do Brasil com leiloeiros variados. Leilões grandes (100 a 1.100 lotes) a cada 1 a 2 meses; buscar a agenda com `WebSearch` ("leilão Santander imóveis novembro 2026").
2. **Portais de venda direta** (sem pregão, aceita proposta): Santander Imóveis e Seu Imóvel BB, ambos operados pela **Resale**; Emgea também vende via Resale. Bom para quem aceita negociar sem disputa. **[conferir URLs atuais]**
3. **Agregadores** (seção 3).

## 5. Leiloeiros (fonte da verdade do edital)

| Leiloeiro | Perfil | Site | Como navegar |
|---|---|---|---|
| Zuk (Portal Zuk) | Maior em imóveis de bancos (Itaú, Santander, Bradesco) e judiciais | portalzuk.com.br; editais em `documentacaoleilao.portalzuk.com.br` | Listagem dinâmica; ler pelo navegador, lote a lote |
| Mega Leilões | Judiciais do TJSP e bancos (Santander, Itaú, Bradesco, Sicoob); comissão 5% | megaleiloes.com.br | Listagens paginadas por query string; editais em PDF |
| Frazão Leilões | Judiciais e Itaú | frazaoleiloes.com.br | Páginas de lote renderizadas no servidor; tem `sitemap-lotes.xml` e `sitemap-leiloes.xml` |
| Biasi Leilões | Santander, Itaú | biasileiloes.com.br | Navegador |
| Sodré Santoro | Tradicional, imóveis e bens diversos | sodresantoro.com.br | Navegador |
| Superbid Exchange, Sold | Plataforma multi-leiloeiro; imóveis de empresas e bancos | superbid.net | Navegador |
| Freitas, Fidalgo, Saraiva, Franco, Pestana, Leilão Brasil | Credenciados da Caixa e de bancos; judiciais | buscar pelo nome e conferir (seção 7) | — |

Lotes "encerrados" ou "arrematados" mostram o valor final: guardar como piso de preço de leilão da cidade (serve à avaliacao-imoveis).

## 6. Leilão judicial

Execuções (condomínio, banco, trabalhista) saem por leiloeiros credenciados no tribunal de cada estado. 1ª praça pela avaliação judicial; 2ª praça a partir de 50% (abaixo disso é preço vil). Risco maior de recurso e anulação; posse leva meses. Localizar pelos agregadores e pelos leiloeiros acima, filtrando "judicial". Sempre anotar número do processo e vara: a análise jurídica precisa disso.

## 7. Sites falsos

Golpe comum em 2024-2026: site clonado de leiloeiro, com lote real e boleto falso. Conferir: domínio idêntico ao da tabela acima; leiloeiro com matrícula na Junta Comercial do estado; pagamento só em conta do leiloeiro ou do banco vendedor, nunca de pessoa física; ninguém negocia lance por WhatsApp. Não seguir link de anúncio pago.

## 8. Checklist por lote (preencher o CSV)

1. Fonte e link do edital original.
2. Cidade, bairro, endereço, matrícula e cartório.
3. Tipo, área privativa (ou total, marcada), quartos, vagas, andar.
4. Modalidade e etapa (1º ou 2º leilão, venda direta...), data e hora, prazo de habilitação.
5. Lance mínimo e avaliação do edital.
6. Ocupação declarada (`sim`, `nao` ou `?`); débitos de condomínio e IPTU e quem paga.
7. Forma de pagamento (à vista, parcelas, financiamento, FGTS) e comissão do leiloeiro.
8. Ações judiciais citadas.
9. Condomínio e IPTU mensais (para `custo_mensal`) e estado aparente (para `reforma`).
10. O que muda o preço: sem elevador, fração ideal, imóvel em construção, comercial em prédio residencial.
