# claude-skills

*English below · [Português mais abaixo](#português)*

Six [Claude skills](https://docs.anthropic.com/en/docs/claude-code/skills) I built for real work: pricing, inbox triage, executive documents, presentations and real-estate valuation. Each one is measured. **Every skill ships with eval cases, and the skills were benchmarked against the same model without them, graded blind.**

| | With skill | Without skill |
|---|---|---|
| 6 new eval cases, 42 criteria, blind grading | **98%** | 64% |

[Full benchmark, method and caveats →](benchmark/README.md)

<p>
  <img src="benchmark/exemplos/deck-capa.png" width="49%" alt="Deck made with montar-apresentacao">
  <img src="benchmark/exemplos/deck-slide5.png" width="49%" alt="Slide marking an unconfirmed claim">
</p>

## The skills
| Skill | What it does | Evals |
|---|---|---|
| [precificar](skills/precificar) | Prices products, menu items, nightly rentals or services. It works from the real replacement cost and the deductions, then positions against the market by percentile. It runs the volume break-even math before any raise, proposes a test, and never applies a price without approval. | 2 cases: 7/7 and 7/7 with the skill, 5/7 and 3/7 without |
| [limpar-inbox](skills/limpar-inbox) | Gmail triage through the connector. Pending items get a star, the rest is archived. It checks sent mail before calling anything pending, and **never deletes, sends, drafts or marks spam**. | 2 cases: 9/9 and 5/5 with the skill, 7/9 and 2/5 without |
| [documentos-executivos](skills/documentos-executivos) | Turns notes into PDF (HTML → Playwright) or Word for partners and clients. Unconfirmed facts are marked, the page size fits where the reader reads, and **every page is checked as an image before delivery**. | 1 case: 8/8 with the skill, 7/8 without (iteration 2) |
| [montar-apresentacao](skills/montar-apresentacao) | Decks and proposal documents where every title is the page's conclusion. It writes the text before the visual, applies TV readability rules and checks every page as an image. | 1 case: 8/8 with the skill, 4/8 without (iteration 2) |
| [avaliacao-imoveis](skills/avaliacao-imoveis) | Brazilian real-estate valuation anchored on what actually closed (ITBI, registry, auctions), not on listing prices. It returns market value, a quick-sale value and an auction bid cap. | 2 cases: 100% with the skill, 88% without |
| [oportunidades-leilao](skills/oportunidades-leilao) | Funnel from hundreds of auction lots to 5–10 candidates, each with margin math and market context. | 3 cases, comparison not yet run |

## How they were built
- **Distilled from real work.** Each skill came out of tasks I kept repeating: a partners' plan that went through 20+ versions, pricing for a vending machine and an Airbnb listing, inbox clean-ups. The rules carry the reason they exist.
- **Safety written as rules, then tested.** The inbox skill forbids destructive and outbound actions. The eval checks that the model does not slip into them when the user asks it to "just reply".
- **Iterated with evidence.** Iteration 1 graders found that the PDF skill used A4 for phone readers and the deck skill used text too small for a TV. The skills were fixed and re-run; both cases went to 8/8.

## Install
Copy a folder from `skills/` to `~/.claude/skills/`. The skills are written in Portuguese, because they were built for Brazilian businesses. The scripts need Python 3; `documentos-executivos` also needs Playwright (`pip install playwright pypdfium2 pillow python-docx` and `python -m playwright install chromium`).

Built by João Victor Medawar Machado with Claude Code. MIT license.

---

## Português

Seis skills do Claude feitas para trabalho real: preço, triagem de e-mail, documento executivo, apresentação e avaliação de imóvel. Cada uma traz casos de avaliação e foi comparada com o mesmo modelo sem a skill, com avaliação às cegas: **98% dos critérios com as skills contra 64% sem.**

A iteração 2 corrigiu o que os avaliadores acharam: o formato do PDF para leitura no celular e a legibilidade dos slides na TV.

Método e ressalvas estão em [benchmark/README.md](benchmark/README.md).
