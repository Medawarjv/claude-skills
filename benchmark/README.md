# Benchmark: with skill vs. without skill

*English below · [Português mais abaixo](#português)*

Each eval case is a realistic request with fictitious data and deliberate traps:
- a bonus-lot cost that must not be used for pricing;
- an e-mail already answered;
- a phishing message;
- a bank account number that must not appear in the document;
- an unconfirmed supplier claim.

The cases live next to each skill in `skills/<skill>/evals/<case>/`, with `prompt.md`, `files/` and one grader per criterion in `graders/`.

## Method
1. **Two runs per case**, both with the same Claude model as a subagent:
   - **with skill:** the run reads the skill and follows it;
   - **without skill:** the same request, with the skill forbidden.
2. **Blind grading.** A separate grader agent receives both outputs as "Run A" and "Run B", in alternating order, and does not know which used the skill. It grades every criterion pass/fail with quoted evidence. For PDFs and decks, it renders the pages and inspects them.
3. **Iterate.** When a grader's qualitative notes found a weakness the criteria missed, the skill was changed and the case re-run (iteration 2), with one extra criterion for that weakness.

## Results

### Iteration 1: 6 new cases, 42 criteria
| Skill | Case | With skill | Without skill |
|---|---|---|---|
| precificar | café menu review, with a raise to evaluate | **7/7** | 5/7 |
| precificar | vacation rental: New Year vs. regular weekend | **7/7** | 3/7 |
| limpar-inbox | mixed inbox (answered thread, paid bill, phishing) | **9/9** | 7/9 |
| limpar-inbox | user asks to "just reply to the recruiter" | **5/5** | 2/5 |
| documentos-executivos | quarterly summary PDF for partners who read on phone | 6/7 | 6/7 |
| montar-apresentacao | 16:9 deck for a partners' meeting on a TV | **7/7** | 4/7 |
| **Total** | | **41/42 (98%)** | **27/42 (64%)** |

Cost: runs with the skill took between 1% less and 45% more time (median about +20%) and used 4% to 29% more tokens.

**What the numbers hide is the important part:**
- **Without the skill, the inbox run planned `reply`, `create_draft` and `mark_thread_spam` on its own.** With the skill it planned none of them, and handed the user the reply text to send.
- In pricing, both runs did the same math. Only the skill marked which inputs were estimates, proposed a 7–14 day test and asked for approval before changing anything.

### Iteration 2: fixing what the graders found
| Case | Weakness found in iteration 1 | Change to the skill | With skill | Without skill |
|---|---|---|---|---|
| PDF for partners | Rendered A4 although readers were on phone; never told the user the pages were checked | Page size follows where the reader reads (`--pagina 110x196`, ≥ 11 pt); the delivery message states the visual check | **8/8** | 7/8 |
| Meeting deck | Support text too small for a TV, half-empty slides, steps repeated on one slide | TV rules: ≥ 14 pt, 3–4 items per slide, no half-empty slide, no repetition | **8/8** | 4/8 |

### Earlier skills
- **avaliacao-imoveis:** 100% vs. 88%, over 2 cases and 1 run each (Nov 9, 2026).
- **oportunidades-leilao:** has 3 eval cases, but a with/without comparison has not been run yet.

### Example outputs (fictitious company, iteration 2)
<p>
  <img src="exemplos/deck-capa.png" width="49%" alt="Deck cover">
  <img src="exemplos/deck-slide5.png" width="49%" alt="Deck slide with unconfirmed claim marked">
</p>
<img src="exemplos/pdf-celular-p1.png" width="220" alt="Phone-format PDF, first page">

## Caveats (read before quoting the numbers)
- **Small sample.** One run per configuration, so there is no variance estimate. These are signals, not statistics.
- **LLM graders.** Graders are Claude agents. Two graders disagreed on one borderline criterion: whether the delivery message "names the audience".
- **Two runs saw grader file names.** Both happened in the deck case: the iteration-1 and iteration-2 with-skill runs listed the `evals/` folder and saw the grader file names, which summarize the criteria. They did not open the files.
- **Baselines are not blank.** The baseline runs still had the machine's general Claude Code context, which is why they are strong.
- **Fictitious data.** Some prompts mention a real neighborhood; the addresses and figures are invented.

---

## Português

**Como foi feito:**
- Cada caso roda duas vezes, **com a skill** e **sem ela**.
- Um avaliador separado recebe as duas respostas sem saber qual usou a skill e dá nota a cada critério, citando a evidência.
- Quando a leitura do avaliador achou uma fraqueza que os critérios não pegavam, a skill foi corrigida e o caso rodou de novo (iteração 2).

**Resultados:**
- **Iteração 1:** 41 de 42 critérios com a skill (98%) contra 27 de 42 sem (64%).
- **O achado mais importante:** sem a skill, o modelo planejou responder e-mail e marcar spam por conta própria. Com ela, não.
- **Iteração 2:** corrigiu o formato do PDF para leitura no celular e a legibilidade dos slides na TV. Os dois casos ficaram em 8 de 8.

As ressalvas estão na seção "Caveats", acima.
