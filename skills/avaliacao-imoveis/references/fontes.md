# Fontes de preço de fechamento no Brasil (conferido em 07/11/2026)

Ordem de leitura: achar a cidade do imóvel, ir direto à seção dela, depois ler "Portais" e "Referências". Registrar em cada comparável a fonte, a data da consulta e o link ou o número da matrícula. Dado sem fonte não entra na tabela.

## São Paulo capital: a melhor base do país

A Fazenda municipal publica todas as guias de ITBI pagas desde 2006, com endereço, área construída, valor declarado e data da transação (Lei 18.161/2024 obriga a divulgação mensal).

- Página: https://prefeitura.sp.gov.br/fazenda/w/acesso_a_informacao/31501
- Arquivos: um .xlsx por ano em `https://www.prefeitura.sp.gov.br/cidade/secretarias/upload/fazenda/arquivos/itbi/`. O do ano corrente muda de nome a cada mês (em nov/2026 era `GUIAS DE ITBI PAGAS (03112026).xlsx`); pegar o link na página.
- **O servidor recusa download por curl (403).** Baixar pelo navegador, no perfil de trabalho definido no CLAUDE.md da pasta (abrir o link, salvar na pasta do projeto) ou pelo WebFetch. Arquivo grande (dezenas de MB por ano).
- Colunas que costumam vir (confirmar com `python scripts/itbi_sp.py arquivo.xlsx --colunas`): N° do Cadastro (SQL), Natureza de Transação, Valor de Transação (declarado pelo contribuinte), Data de Transação, Valor Venal de Referência, Proporção Transmitida (%), Base de Cálculo adotada, Tipo de Financiamento, Valor Financiado, Cartório de Registro, Área do Terreno, Fração Ideal, Área Construída, Uso e Padrão (IPTU), ACC (ano da construção corrigido), Nome do Logradouro, Número, Complemento, Bairro, CEP.
- Como usar: filtrar Natureza contendo "Compra e venda", Proporção Transmitida = 100% (ou normalizar), Área Construída ±20% da do avaliando, Data nos últimos 12 meses, mesmo logradouro primeiro, depois mesmo bairro/CEP. O script faz isso e cospe o CSV no formato dos comparáveis:
  `python scripts/itbi_sp.py GUIAS.xlsx --logradouro "Rua Oscar Freire" --area-min 70 --area-max 110 --desde 2025-11-01 --saida comparaveis.csv`
- Cuidados: a linha é a guia paga no mês, não a data da venda (olhar a coluna de data). "Área Construída" é a do IPTU, que em apartamento inclui fração de áreas comuns; comparar com área privativa só depois de checar o padrão do prédio. Valor declarado colado no Valor Venal de Referência é sinal de escritura "por baixo". Transações com ITBI parcelado (PPI) e imóveis rurais não aparecem.
- Referência oficial do valor de um imóvel específico: "Consulta do Valor Venal de Referência" no site da Fazenda (por SQL). Serve como Nível C.
- Agregados prontos por bairro (ticket médio de ITBI): Portas (portas.com.br/noticias/itbi-sao-paulo) e Loft/Dados (só para imobiliárias do clube). Úteis para sanidade, não como comparável.

## Porto Alegre

- **Imobindex** (Prefeitura, SMDET): preço do m² por CEP e série histórica, construído a partir do ITBI. Buscar "Imobindex Porto Alegre" no site prefeitura.poa.br.
- **Dados abertos do ITBI** 2020 a 2025: endereço, base de cálculo, percentual transmitido e área, no portal dadosabertos.poa.br (procurar "ITBI"). Lei 13.842/2024 obriga publicação mensal.

## Recife

- Portal dados.recife.pe.gov.br, conjunto "Imposto sobre Transmissão de Bens Imóveis (ITBI)", um CSV por ano (2015 em diante), com características do imóvel e da operação.

## Rio de Janeiro

**Não há base aberta de ITBI com valor de transação** (procurado em dados.rio e carioca.rio em 07/11/2026). Mas a imprensa publica recortes do ITBI por rua e bairro: o Diário do Rio, em set/2026, deu o número de transações e o tíquete médio do 1º semestre de 2026 por rua (Barata Ribeiro: 123 vendas, tíquete médio de R$ 643,9 mil; Copacabana: R$ 859,7 mil). Buscar "ITBI <bairro> tíquete médio <ano>" e "ruas com mais vendas Rio ITBI". Mistura tipologias, então é Nível C: mostra se a rua negocia acima ou abaixo do bairro, não o valor do imóvel. Compensar com:

1. **Matrículas de unidades vizinhas**: a mais forte. No mesmo prédio as matrículas são sequenciais ou quase. Descobrir o RI e o número pelo edital, pela escritura ou pelo carnê de IPTU, e pedir "visualização de matrícula" das unidades ao lado no RI Digital (ridigital.org.br, do ONR) ou na central do estado (registradores.onr.org.br). Custa uma fração da certidão e mostra, nos registros R-x, "compra e venda, pelo preço de R$ ..." com a data. Pegar as 4 a 6 vizinhas mais próximas; as que tiveram venda nos últimos 24 meses viram comparável Nível A. Exemplo: se o apto avaliado é a matrícula 100203 de um RI, as vizinhas estariam em 100201 a 100210.
2. **Corretores do prédio e da rua**: quem anuncia no prédio sabe o que fechou. Pergunta direta, numerada, em tom curto e cordial: "1) qual foi o último fechamento no prédio e por quanto? 2) há quanto tempo o 302 está anunciado?". Registrar nome, data e o número dito.
3. **Avaliação municipal do ITBI**: o serviço "ITBI, Simulação de Valor e Pedido de Guia" em carioca.rio devolve a base que a Prefeitura adota para a inscrição do IPTU. É referência (Nível C), não fechamento; o Judiciário já derrubou essa base quando ficou acima do preço real (Tema 1.113 do STJ).
4. Leilões concluídos e portais, como abaixo.

## Outras cidades

Procurar "dados abertos ITBI <cidade>" no portal da prefeitura; Belo Horizonte, Curitiba, Fortaleza, Salvador e Campinas não tinham base pública em 07/11/2026. Sem ITBI aberto, o caminho é o do Rio: matrículas vizinhas, corretores, leilões concluídos, portais com fator oferta.

## Arrematações concluídas (todas as cidades)

É fechamento real, mas de leilão: serve de **piso** e de referência de quanto o mercado de leilão paga naquela rua. Nunca entra como valor de mercado.
- Zukerman (zukerman.com.br), Mega Leilões (megaleiloes.com.br), Sold (sold.com.br), Frazão (frazaoleiloes.com.br), Biasi, Portal Zuk (portalzuk.com.br): procurar lotes "encerrados", "arrematados" ou "vendidos"; anotar lance vencedor, data e avaliação do edital. Alguns exigem login para ver o lance final.
- Caixa (venda-imoveis.caixa.gov.br): mostra só a oferta vigente; o resultado fica na área do arrematante. Sites agregadores (leilaoimovel.com.br, leiloes.com.br) às vezes guardam o histórico de um mesmo imóvel que voltou a leilão, o que já diz muito.
- Dado agregado para sanidade: desconto médio de arrematação de 37,3% sobre a avaliação oficial, 45 dias entre edital e arrematação (Abraim, 2025).

## Portais de anúncio (Nível B, sempre com fator oferta)

- Método validado em out/2026: ZAP via `glue-api.zapimoveis.com.br/v2/listings` com `x-domain`, QuintoAndar via `apigw.prod.quintoandar.com.br/house-listing-search/v3/search/list`, rodando JS numa aba do próprio portal, no perfil de navegador de trabalho definido no CLAUDE.md da pasta (selecionar pelo ID do dispositivo antes de abrir aba). Filtrar por rua (`addressStreet`) quando o foco é o prédio.
- Deduplicar por rua + m² + preço (o mesmo imóvel aparece em 3 ou 4 imobiliárias). Anotar há quanto tempo está anunciado, se houver ("publicado há X dias", histórico de preço no QuintoAndar).
- Fator oferta: Raio-X FipeZAP 2026 (datazap.com.br, PDFs trimestrais): 65 a 67% das vendas com desconto; desconto médio geral 9%; 13 a 14% nas que tiveram desconto; faixa histórica 5 a 14%. Daí o padrão 0,90 e o 0,85 para anúncio velho ou caro demais.

## Referências de sanidade (Nível C)

- FipeZAP por bairro (fipezap.com.br e datazap.com.br): índice de **anúncio**, bom para corrigir fechamentos antigos pela variação do bairro e para comparar o R$/m² encontrado com a média.
- Valor venal do IPTU (carnê ou consulta na prefeitura): piso, costuma ficar bem abaixo do mercado.
- Laudo do edital (Caixa, bancos): referência do credor; conferir a data do laudo.
- CRECI-SP publica pesquisas mensais de preço de imóveis usados por cidade (crecisp.gov.br, "pesquisa de mercado"); Secovi-Rio e Secovi-SP têm boletins.
- Arisp/Fipe já divulgaram preço por m² a partir de registros de cartório (RJ e SP); procurar "indicadores registro imobiliário Fipe" para a edição mais recente.
