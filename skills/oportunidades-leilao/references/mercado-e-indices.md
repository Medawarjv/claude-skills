# Mercado de venda comum e índices de valorização

Duas perguntas, duas partes. A Parte 1 responde "quanto se pede por um imóvel como este lote"; a Parte 2, "esta cidade está subindo ou caindo". Métodos da Parte 1 testados em 09/11/2026 (Ribeirão Preto). Números de índice aqui são referência datada: buscar a edição mais recente antes de pôr no relatório.

## Sumário
- Parte 1: anúncios dos portais (convenção do valor, ZAP, QuintoAndar, outros, limites da ferramenta, do anúncio ao valor)
- Parte 2: índices (tabela de fontes, cidades sem índice, referência de set/out 2026, como classificar)

## Parte 1: anúncios dos portais

### Convenção do valor

Anúncio é pedido, não fechamento: 65 a 67% das vendas fecham com desconto, em média 9% abaixo do anúncio (Raio-X FipeZAP 2026). Nesta skill o `valor_mercado` entra como o **pedido, sem ajuste**; quem desconta é a triagem (deságio de liquidez de 10% e desconto de negociação de 5%, do JSON). A avaliacao-imoveis usa outra convenção (fator de oferta já no comparável): ao trazer um valor dela, usar o pedido ou avisar na observação.

### Como ler os portais

Sempre pela interface, no perfil de navegador de trabalho definido no CLAUDE.md da pasta (selecionar pelo ID do dispositivo antes de abrir aba), com `navigate` e depois `javascript_tool`. **Não chamar as APIs internas dos portais** (`glue-api.zapimoveis.com.br`, `apigw.prod.quintoandar.com.br`): neste ambiente a chamada é barrada como contorno de acesso, mesmo tendo funcionado em outra sessão. Não insistir.

Limites do `javascript_tool` que custam tempo se esquecidos:
- A saída é cortada perto de 1.000 caracteres. Devolver formato compacto (30 anúncios cabem com a rua cortada em 9 letras).
- Saída que parece conter cookie ou query string volta `[BLOCKED: Cookie/query string data]`. Não devolver `innerText` cru de card: extrair só dígitos e texto curto; se precisar de texto corrido, trocar `R$` por `RS` e tirar `=`, `&` e `?`.
- IIFE `async` devolve `{}`. Usar `await` no nível de cima e terminar com a expressão a devolver.
- `get_page_text` perde blocos em páginas longas; `document.body.innerText` pelo `javascript_tool` é mais confiável.

### ZAP (e VivaReal, mesmo grupo)

URL: `https://www.zapimoveis.com.br/<venda|aluguel>/apartamentos/<uf>+<cidade>++<bairro>/` (dois `+` antes do bairro). Bairro abreviado como o site faz: `jd-` para Jardim, `vl-` para Vila; nomes sem prefixo vão inteiros (`campos-eliseos`). Exemplo: `.../venda/apartamentos/sp+ribeirao-preto++jd-heitor-rigon/`. Filtros: `?areaMinima=44&areaMaxima=66`; paginação `?pagina=2`. Conferir o `h1`: repete o bairro por extenso e dá o total de anúncios (medida de liquidez). Para casas, trocar `apartamentos` por `casas`.

A lista é virtualizada (só os cards visíveis têm texto), por isso o extrator rola a página e acumula. Trocar `Ribeirão Preto` pelo nome da cidade:

```js
const acc={}; const grab=()=>{ [...document.querySelectorAll('[data-cy="rp-property-cd"]')].forEach((c,idx)=>{ const t=c.innerText; const pr=(t.match(/R\$\s*([\d.]+)/)||[])[1]; if(!pr) return; const cd=(t.match(/Cond\.\s*R\$\s*([\d.]+)/)||[])[1]||''; const ar=(t.match(/(\d+)\s*m²/)||[])[1]; const q=(t.match(/quartos\s*\n\s*(\d+)/i)||[])[1]||''; const lines=t.split('\n').map(s=>s.trim()).filter(Boolean); const i=lines.findIndex(s=>/Ribeirão Preto$/.test(s)); const rua=(i>=0&&lines[i+1]?lines[i+1]:'').replace(/^(Rua|Avenida)\s+/,'').replace(/^(Professor|Doutor)\s+/,'').slice(0,9); acc[idx]=[pr.replace(/\./g,''),ar,q,cd.replace(/\./g,''),rua].join('/') }) }; window.scrollTo(0,0); await new Promise(z=>setTimeout(z,400)); for (let y=0; y<document.body.scrollHeight; y+=500){ window.scrollTo(0,y); await new Promise(z=>setTimeout(z,450)); grab(); } window.__rows=Object.values(acc); (document.querySelector('h1')?.innerText||'').slice(0,60)+' n:'+window.__rows.length+' | '+window.__rows.join('|')
```

Devolve `<h1> n:30 | preço/m²/quartos/condomínio/rua|...`, por exemplo `112 Apartamentos para venda em Jardim Ouro Br n:30 | 145000/44/2/317/Aylton Ri|170000/41/2/330/Aylton Ri`. Colar a parte depois de ` | ` no `--linhas` do `comparaveis.py adicionar`. Na página de aluguel o mesmo extrator serve (o primeiro campo é o aluguel).

Se o seletor `[data-cy="rp-property-cd"]` não achar nada, o site mudou: inspecionar um card e ajustar, anotando aqui o novo seletor com a data.

### QuintoAndar

URL: `https://www.quintoandar.com.br/comprar/imovel/<bairro-por-extenso>-<cidade>-<uf>-brasil/apartamento` (para aluguel, `/alugar/imovel/...`). O site pode corrigir o slug (Campos Elíseos virou `campos-elisios`) e a busca traz ruas de fora do bairro: filtrar por rua e área depois. Esperar uns 3 segundos após o `navigate`.

```js
const rows=[...document.querySelectorAll('[data-testid="house-card-container"]')].map(c=>{const t=c.innerText; const pr=(t.match(/R\$\s*([\d.]+)/)||[])[1]||''; const cd=(t.match(/R\$\s*([\d.]+)\s*Condo/)||[])[1]||''; const ar=(t.match(/(\d+)\s*m²/)||[])[1]||''; const q=(t.match(/(\d+)\s*quarto/)||[])[1]||''; const rua=(t.split('\n').map(s=>s.trim()).filter(s=>/Ribeirão Preto/.test(s))[0]||'').replace(/^(Rua|Avenida)\s+/,'').slice(0,12); return [pr.replace(/\./g,''),ar,q,cd.replace(/\./g,''),rua].join('/')}); document.title.slice(0,50)+' | '+(document.body.innerText.match(/(\d+)\s*\n?\s*apartamentos/)||[])[1]+' aptos | n:'+rows.length+' | '+rows.join('|')
```

Mesmo formato de saída. O 4º campo aqui é condomínio + IPTU somados (não comparar com o condomínio do ZAP). Sem rolar vêm de 9 a 23 cards, o que basta como segunda fonte.

### OLX, Imovelweb, Loft, Chaves na Mão

Mesma abordagem: abrir a busca por bairro, ler os cards e devolver no formato compacto. A OLX costuma bloquear a extensão; se travar, seguir sem ela e declarar. A Loft publica páginas de preço do metro quadrado por bairro, úteis como checagem rápida nas capitais.

### Do anúncio ao valor de mercado

Feito pelo `scripts/comparaveis.py calcular` (regras no cabeçalho do script). O que decidir à mão:
- **Grupo**: bairro quando o lote é típico dele; nome do condomínio ou da rua quando o prédio destoa. No teste de Ribeirão Preto, um prédio valia R$ 212 mil pelos anúncios do próprio edifício e R$ 274 mil pela mediana do bairro.
- **Amostra mínima**: 6 anúncios válidos. Menos que isso, ampliar para bairro vizinho equivalente ou declarar confiança baixa.
- **Aluguel**: rentabilidade bruta = aluguel mediano × 12 / valor de mercado. Referência de set/2026 (FipeZAP): 6,1% ao ano na média do país, 6,4% em São Paulo, 7,9% a 8,4% em Campinas, Santos, Ribeirão Preto e Praia Grande. Muito acima disso em apartamento popular costuma indicar preço de venda deprimido, não aluguel alto.

Para o finalista, trocar anúncio por fechamento real (ITBI, matrículas) é trabalho da avaliacao-imoveis.

## Parte 2: valorização e crescimento

| Fonte | O que mede | Cobertura | Onde | Como ler |
|---|---|---|---|---|
| **FipeZAP venda e locação** | Preço de **anúncio**, R$/m² e variação | Mensal; 56 cidades na venda (22 capitais e cidades grandes do interior e litoral), 36 na locação | PDF em `https://downloads.fipe.org.br/indices/fipezap/fipezap-AAAAMM-residencial-venda.pdf` (e `-residencial-locacao.pdf`); página em fipe.org.br/pt-br/indices/fipezap | Termômetro do pedido. As cidades fora das capitais estão numa tabela perto da página 6. O PDF precisa ser lido com `pymupdf` (o leitor padrão falha sem poppler). Comparar sempre na mesma base (12 meses) |
| **IGMI-R** (Abecip + FGV) | Preço por **laudos de avaliação** de financiamentos | Mensal; 10 capitais e Brasil | abecip.org.br | Costuma vir acima do FipeZAP; divergência grande pede investigação |
| **Índice de Aluguel QuintoAndar Imovelweb** | Aluguel pedido e contratado | Mensal; principais capitais (`?cidade=sao`, `rio`, `bhe`, `poa`, `bsb`) | quintoandar.com.br/newsroom/indice-de-aluguel/ | Aluguel subindo mais que venda melhora o plano B |
| **IVAR** (FGV) | Aluguel de novos contratos | Mensal; 4 capitais | portal.fgv.br/ibre | Checagem do aluguel real |
| **Indicadores Imobiliários Nacionais** (CBIC) | Lançamentos, vendas e oferta de novos | Trimestral; 221 cidades | cbic.org.br | Estoque alto pressiona preço de usado |
| **Abrainc-Fipe** | Lançamentos e vendas das grandes incorporadoras | Mensal | abrainc.org.br | Complementa a CBIC |
| **Secovi-SP** | Vendas, velocidade e estoque em SP; estudos do interior com a Brain | Mensal | secovi.com.br | Melhor dado de velocidade de venda na capital paulista |
| **CRECISP** | Pesquisa mensal de vendas e locações por cidade e região do estado de SP | Mensal | crecisp.gov.br | Substituto para cidades paulistas sem índice |
| **IBGE** | População, renda, PIB municipal | Anual e Censo 2022 | cidades.ibge.gov.br, sidra.ibge.gov.br | Cidade que cresce sustenta preço |
| **Banco Central** | Selic, crédito imobiliário, inadimplência | Mensal | bcb.gov.br | Selic alta encarece o comprador final e aumenta a oferta de retomados |
| Imprensa especializada | Resumo e ranking das edições | — | portas.com.br, infomoney.com.br, forbes.com.br/forbes-real-estate | Linkar a edição e o mês; conferir na fonte quando o número decidir algo |

**Cidade sem índice.** IGMI-R, Índice QuintoAndar e IVAR não cobrem interior. Usar FipeZAP (se a cidade estiver entre as 56), CRECI ou Secovi estadual, e a própria amostra de anúncios (variação de preço entre anúncios novos e antigos não serve; não inventar série). Escrever "sem índice para a cidade" na coluna.

### Referência de setembro e outubro de 2026

Conferir cada número na fonte citada antes de usar.

- **FipeZAP venda** (set/2026): +5,5% em 12 meses, R$ 10 mil/m² na média das 56 cidades. Capitais com maior alta em 12 meses até agosto: Manaus 11,4%, Salvador 10,8%, Vitória 10,2%, Brasília 9,4%. Vitória é a mais cara (R$ 15,4 mil/m²).
- **São Paulo capital** atrás da média: venda +3,6% em 12 meses (abaixo do IPCA), bairros nobres parados, estoque recorde de novos (90,6 mil unidades, Secovi-SP).
- **Interior e litoral paulista** valorizam mais: Campinas +11,2%, São Vicente +11,0%, Santos +9,4%; Ribeirão Preto +5,6% (out/2026, parada nos dois últimos meses).
- **Outras capitais**: Florianópolis +8,3%, Goiânia +7,1%; Rio com venda +5,6% e aluguel +14,8%; Belo Horizonte e Curitiba perto de +2%.
- **IGMI-R** (set/2026): +12,6% em 12 meses, desacelerando; Recife 20,7%, Salvador 16,2%.
- **Aluguel**: +9,1% em 12 meses (FipeZAP locação), quase o dobro da venda.
- **Novos**: vendas +5,4% no 1º semestre de 2026 (CBIC), lançamentos −1,3% no 2º trimestre, Minha Casa Minha Vida com mais da metade das vendas.
- **Leilões**: SP e RJ concentram mais de 40% das vendas; a lista da Caixa de 06/11/2026 tinha 21 mil imóveis em 16 estados, com RJ, GO e SP na frente.

### Como classificar a cidade

- **Aquecida**: venda e aluguel acima da inflação em 12 meses, estoque de novos caindo, população e renda em alta.
- **Estável**: variação perto da inflação, estoque equilibrado. Exigir confiança alta no valor de mercado antes de aprovar.
- **Em queda ou encalhada**: preço abaixo da inflação ou caindo, estoque de novos alto, muitos anúncios parados. Só aprovar com margem pessimista folgada e aluguel que pague o capital.

Dizer no relatório o critério usado e o mês de cada índice.
