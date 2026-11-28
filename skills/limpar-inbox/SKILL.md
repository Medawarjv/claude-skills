---
name: limpar-inbox
description: "Triagem do Gmail do usuário pelo conector mcp__claude_ai_Gmail__* - lê a caixa de entrada, separa o que está pendente (estrela + etiqueta) e arquiva o resto sem apagar nem enviar nada. Use quando o usuário pedir /limpar-inbox, \"organiza meus e-mails\", \"lê meus e-mails e me diz o que tá pendente\", \"limpa minha caixa de entrada\", \"o que tem de novo no Gmail\"."
---

# /limpar-inbox

Deixa a caixa de entrada só com o que está pendente, tudo com estrela; o resto arquivado, nada apagado, nada enviado. Responder em pt-BR, curto.

## Antes de começar
- O conector do Gmail alcança a caixa do usuário que está conectada a ele. Confirmar qual é, se houver dúvida.
- Ler as notas/memória do projeto, se houver, para saber o que já está em andamento (candidaturas enviadas, boletos pagos, decisões pendentes). O usuário resolve coisas por fora e nem sempre conta: **conferir `in:sent` antes de dizer que algo está pendente**.
- Não precisa de navegador. Se um pendente exigir ação em site (Gupy, LinkedIn, formulário), isso fica para depois da triagem, com o perfil de navegador de trabalho definido no CLAUDE.md da pasta (selecionar pelo ID do dispositivo antes de abrir aba).

## Proibido
- `trash_thread`, `trash_message`, `mark_*_spam`, `delete_draft`, `delete_label`: **nunca**. Arquivar é só tirar a etiqueta INBOX.
- `send_message`, `reply`, `forward`, `create_draft`: **nunca** nesta skill. Se houver resposta a dar, redigir o texto na conversa e o usuário decide.
- Não mexer em rascunhos criados por rotinas automáticas do usuário (por exemplo, um radar semanal gerado por uma rotina na nuvem).
- Não criar etiqueta nova sem necessidade clara; se criar, avisar. Não usar etiquetas que o usuário marcou como fora de uso.

## Etiquetas
Usar as etiquetas que o usuário já usa; pegar os IDs com `list_labels`: eles mudam de conta para conta, então não decorar.

## Passos
1. **Listar a caixa:** `search_threads` com `in:inbox`, `view: THREAD_VIEW_SUMMARY`, `pageSize: 50`, seguindo o `pageToken` até acabar. Não abrir cada e-mail: a lista basta na maioria dos casos. Abrir (`get_thread`) só o que parecer pendente e precisar de detalhe (prazo, valor, pergunta feita).
   - Alertas de vaga do LinkedIn gastam muito contexto. Ler só o resumo; a vaga em si se lê pela API pública `https://www.linkedin.com/jobs-guest/jobs/api/jobPosting/<id>`.
2. **Conferir o que ele já respondeu:** `search_threads` com `in:sent after:<data da última triagem> (<nomes e empresas dos pendentes>)`. Thread com resposta dele e sem réplica nova não é pendente.
3. **Classificar cada thread em uma de duas pilhas:**
   - **Pendente** (fica na caixa, com estrela): boleto ou cobrança a vencer; convite de empresa ou recrutador; formulário ou etapa de processo seletivo parado; mensagem de pessoa (não automática) sem resposta; decisão que depende do usuário (ex.: proposta de um fornecedor, contato que ele pediu para alguém avaliar); documento para assinar; ticket aberto de fornecedor. Boleto já pago ou assunto que ele disse ter resolvido não é pendente.
   - **Arquivar** (sai da caixa): alertas de vaga e digests do LinkedIn, promoções, redes sociais, newsletters, confirmações automáticas (candidatura recebida, pedido, pagamento), recibos, notificações de app, avisos de login, e-mails antigos sem ação.
4. **Etiquetar:** `label_thread` com `STARRED` em todo pendente, mais a etiqueta do assunto quando houver (por exemplo, a de carreira para vagas e recrutadores, a de cada negócio para fornecedores e contabilidade, a de finanças para contas). Threads que vão ser arquivadas também recebem a etiqueta do assunto antes de sair, para serem achadas depois.
5. **Arquivar:** `unlabel_thread` com `labelIds: ["INBOX"]` em cada thread da pilha de arquivar. Trabalhar em lotes: `search_threads` com `in:inbox -is:starred`, `view: THREAD_VIEW_IDS_ONLY`, `pageSize: 50`, arquivar, repetir até a busca voltar vazia. Para os alertas, uma busca dedicada ajuda: `in:inbox -is:starred (from:linkedin.com OR category:social OR category:promotions)`.
6. **Conferir:** `search_threads` com `in:inbox` deve devolver só os pendentes com estrela. Se sobrou algo sem estrela, decidir e repetir.
7. **Relatar na conversa**, nesta ordem:
   - **Pendente**, agrupado em "Com prazo" (data e valor), "Carreira", "Negócios e outros" e "Esperando decisão sua". Uma linha por item com o que falta fazer e, quando houver, a recomendação (ex.: "pagar o valor cheio e encerrar").
   - **Arquivado**, por categoria, com a contagem (alertas do LinkedIn, promoções, confirmações automáticas, recibos, etc.). Dizer que tudo continua em "Todos os e-mails" e nas etiquetas, e que nada foi apagado nem enviado.
   - Uma pergunta só, se precisar: "quer começar por qual?".
8. **Notas do projeto:** se houver notas/memória de prioridades e prazos, atualizar com os pendentes e prazos novos e com o que ele disser que já resolveu. Novidade de carreira (convite, recusa, formulário) vai também para as notas de carreira, se existirem.

## Referência
Uma execução típica: ~210 conversas → 15 pendentes, todas com estrela; nada apagado ou enviado.
