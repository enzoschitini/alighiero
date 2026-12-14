Você dá o mesmo modelo e a mesma tarefa a dois agentes. Um termina. O outro lê o mesmo arquivo seis vezes, esquece uma regra que você deu no começo, roda um comando que você não esperava e depois anuncia que deu tudo certo. A tentação é culpar o modelo. Muitas vezes a diferença está no código em volta dele.

Esse código é o **harness** do agente: o programa que envia texto ao modelo, executa o que o modelo pede, decide o que ele vai ver em seguida e quando tudo termina. Um modelo de linguagem, sozinho, só produz uma saída. Ele trabalha com **tokens**, os pequenos pedaços de texto que lê e escreve, e tudo o que consegue considerar em uma chamada precisa caber na sua **janela de contexto**. É o harness que transforma isso em algo capaz de agir.

Este artigo desmonta o harness peça por peça, para você construir um, escolher um ou descobrir por que o seu se comporta mal.

## O loop

A Anthropic descreve agentes como sendo, em geral, "just LLMs using tools based on environmental feedback in a loop", ou seja, apenas modelos usando ferramentas em um loop, guiados pelo que o ambiente devolve. Uma **ferramenta** (tool) é uma função que você descreve ao modelo: um nome, uma descrição e um esquema dos argumentos. O modelo nunca a executa. Ele emite um pedido estruturado, o seu código (ou o servidor do provedor) executa a operação, e o resultado volta para a conversa.

Na API do Claude, o sinal é o campo `stop_reason`. Enquanto ele disser `tool_use`, você executa as chamadas, anexa os resultados e chama o modelo de novo. A descrição que a OpenAI faz do loop do Codex tem o mesmo formato: inferência, depois uma resposta final ou uma chamada de ferramenta cuja saída é anexada ao prompt, repetindo até o modelo parar de pedir ferramentas.

Em pseudocódigo simplificado:

```python
def run_agent(task, model, tools, policy, limits, trace):
    messages = [task]
    turns, cost = 0, 0.0

    while True:
        # quem impõe o orçamento é o harness, não o modelo
        if turns >= limits.max_turns or cost >= limits.max_cost_usd:
            return stopped("limit", messages)

        reply = model.call(build_context(messages), tools.schemas())
        turns += 1
        cost += reply.cost_usd
        trace.record("model", reply)
        messages.append(reply)

        if reply.stop_reason != "tool_use":
            return finish(reply, messages)  # nem todo outro motivo é sucesso

        results = []
        for call in reply.tool_calls:
            if policy.decide(call) == "allow":  # pode perguntar a uma pessoa antes
                result = tools.execute(call, timeout=limits.tool_timeout)
            else:
                result = error(call, "Denied by policy")
            trace.record("tool", call, result)
            results.append(result)
        messages.append(results)
```

Toda linha que não é `model.call` é uma decisão que alguém tomou. O resto do artigo passa por elas.

## Ferramentas: o que o modelo pode ver e tocar

O conjunto de ferramentas define o que o agente consegue fazer. Ele também ocupa contexto, porque cada definição é um texto que o modelo lê.

Critérios práticos, a maioria tirada das orientações da Anthropic sobre como escrever ferramentas:

- **Menos ferramentas, mais claras.** Mais ferramentas nem sempre dão resultados melhores. Evite embrulhar cada endpoint de API um a um; uma ferramenta pode juntar passos que costumam ser encadeados. Se um engenheiro não sabe dizer qual de duas ferramentas se aplica, não espere que o agente saiba.
- **Saída limitada.** Use paginação, filtros ou truncamento com padrões sensatos e, quando truncar, diga como obter o resto. A Anthropic informa que o Claude Code limita as respostas de ferramentas a 25.000 tokens por padrão.
- **Erros sobre os quais o modelo possa agir.** "Invalid departure date: must be in the future" (data de partida inválida, precisa estar no futuro) permite que o modelo se corrija. Um código opaco, não. O Model Context Protocol (MCP), um padrão aberto para conectar ferramentas a aplicações de IA, diz que os clientes devem repassar ao modelo os erros de execução por esse motivo.

O harness também decide **como** as chamadas rodam. A documentação do Claude Agent SDK diz que ferramentas somente de leitura podem rodar em paralelo, ferramentas que modificam estado rodam uma de cada vez, e ferramentas personalizadas são sequenciais, a menos que você as marque como somente leitura.

A ordem também pesa no custo. O **prompt caching** permite que o provedor reaproveite o processamento de um prompt cujo começo é idêntico ao de um anterior. A OpenAI conta um bug em que o Codex listava as ferramentas MCP em ordem inconsistente e causava perdas de cache. A especificação atual do MCP (datada de 2026-07-28) pede que os servidores devolvam as ferramentas em ordem determinística.

## Planejamento

"Planejamento" pode significar o modelo raciocinando antes de agir, o que acontece dentro da chamada ao modelo. Também pode significar um artefato explícito que o harness oferece: uma ferramenta de lista de tarefas, um arquivo de plano, um modo em que ele pode explorar mas não alterar nada.

O segundo tipo é uma escolha de design, e os padrões variam. O Codex traz uma ferramenta `update_plan`. O Deep Agents, da LangChain, tem uma ferramenta `write_todos` que passou a ser opcional na versão 0.7; a documentação a sugere para tarefas longas de muitos passos, para modelos menos capazes e para interfaces que mostram o progresso.

Para trabalhos longos, uma lista de tarefas dentro da conversa não basta. Em um post de engenharia de novembro de 2025, a Anthropic descreve agentes que trabalhavam ao longo de várias janelas de contexto e falhavam de duas formas: tentavam construir tudo de uma vez, ou olhavam um progresso parcial e declaravam o serviço concluído. A correção ficou no harness e nos prompts: uma primeira sessão que escreve uma lista de funcionalidades em JSON, todas marcadas como reprovadas; sessões seguintes que escolhem uma funcionalidade, testam, fazem commit no git e atualizam um arquivo de progresso.

A lição vale para outros casos: registre o que significa "pronto" como algo verificável, fora da cabeça do modelo.

## Contexto: o que o modelo lê a cada chamada

Um loop básico reenvia um histórico que só cresce: prompt de sistema, definições de ferramentas, instruções do projeto, suas mensagens, cada chamada de ferramenta e cada resultado. O post da Anthropic sobre engenharia de contexto alerta para o **context rot** (deterioração do contexto): à medida que o número de tokens aumenta, cai a capacidade do modelo de recuperar informações deles. Uma janela maior não elimina a necessidade de escolher.

O harness tem várias alavancas:

| Técnica | O que o harness faz | Principal risco |
| --- | --- | --- |
| Limpar resultados antigos de ferramentas | Descarta saídas brutas do fundo do histórico | O modelo precisar de uma delas de novo |
| Compaction (compactação) | Resume o histórico e continua a partir do resumo | Perder um detalhe sutil |
| Busca just-in-time | Guarda caminhos, links ou consultas e carrega o conteúdo quando precisa | Fica mais lento; o agente pode seguir becos sem saída |
| Subagentes | Roda uma subtarefa em um contexto separado e fica só com o relatório | O relatório omitir algo |

Um **subagente** é um segundo agente iniciado pelo primeiro, com contexto próprio. A Anthropic observa que ele pode usar dezenas de milhares de tokens e devolver um resumo que muitas vezes tem de 1.000 a 2.000.

A compactação merece atenção. O Claude Agent SDK compacta automaticamente perto do limite, e a documentação avisa que instruções específicas do começo da conversa podem não sobreviver. Regras permanentes devem ficar no arquivo de instruções do projeto (`CLAUDE.md`), que é reinjetado em toda requisição. O Codex também compacta automaticamente quando passa de um limiar de tokens.

## Memória: o que sobrevive

Contexto é o que o modelo lê agora. **Memória** é o que continua existindo depois que a conversa acaba, ou depois de uma compactação. O modelo não se lembra de nada entre chamadas; se algo persiste, foi o harness que guardou e colocou de volta.

Formas comuns:

- **Arquivos de instruções** carregados no início, como `AGENTS.md` ou `CLAUDE.md`. O Codex limita por padrão a 32 KiB os documentos de projeto que reúne.
- **Notas que o próprio agente escreve** e lê depois, como um `NOTES.md` ou um arquivo de progresso.
- **Skills**: instruções empacotadas das quais só uma descrição curta é carregada de início, e o texto completo é lido quando a tarefa pede.
- **Sessões salvas**, que podem ser retomadas ou bifurcadas.

Três perguntas resolvem a maior parte dos projetos de memória: quem pode escrever nela, quando ela é carregada e como uma informação errada é removida? Uma nota que o agente escreveu num dia ruim vai ser lida como fato num dia bom.

## Permissões

É aqui que a divisão entre modelo e harness mais importa. A documentação do Claude Code é explícita: as regras de permissão são aplicadas pelo Claude Code, não pelo modelo. Instruções no prompt moldam o que o modelo tenta fazer; não mudam o que ele tem permissão para fazer.

No Claude Code, as regras são verificadas na ordem deny (negar), depois ask (perguntar), depois allow (permitir), e a primeira que casar vence. O Deep Agents usa outra convenção nas regras de sistema de arquivos: elas são avaliadas na ordem em que foram declaradas, vence a primeira que casar e, **se nenhuma casar, a operação é permitida**. Para confinar um agente a uma pasta ali, é preciso uma regra final de negação. A mesma documentação diz que essas regras não se aplicam a backends de sandbox capazes de executar comandos arbitrários. Leia os padrões daquilo que você usa.

Um **sandbox** é a imposição pelo sistema operacional ou por um ambiente isolado, que limita o que um comando alcança mesmo que tenha passado pelas regras. Confira também a cobertura dele: o post da OpenAI afirma que o sandbox do Codex ali descrito vale para a ferramenta de shell do próprio Codex, e que ferramentas MCP precisam impor as próprias proteções.

Há ainda a **prompt injection**: texto de uma página web, um email ou um documento que carrega instruções que o modelo pode acabar seguindo. Simon Willison chama a combinação perigosa de "lethal trifecta" (trinca letal): acesso a dados privados, exposição a conteúdo não confiável e capacidade de se comunicar com o exterior. O ponto dele é que um agente com os três pode ser enganado para enviar seus dados para fora, e que um aviso no prompt não é uma defesa confiável. Retirar um dos três é algo que o harness pode fazer.

O MCP acrescenta duas regras relacionadas: as anotações de uma ferramenta (como a alegação de que ela é somente leitura) devem ser tratadas como não confiáveis, a menos que o servidor seja confiável, e deve haver uma pessoa capaz de negar chamadas de ferramentas.

## Limites e parada

O modelo pode parar de pedir ferramentas. Ele também pode continuar indefinidamente. A Anthropic recomenda condições de parada, como um número máximo de iterações.

Não presuma que elas estejam ligadas. No Claude Agent SDK, `max_turns` e `max_budget_usd` **não têm limite** por padrão. O orçamento é conferido depois que a resposta chega, então o gasto pode ultrapassar o teto pelo custo dessa resposta, mais o que os subagentes em execução gastarem antes de parar. Deixe folga. O LangGraph, o runtime que roda por baixo do Deep Agents, tem um `recursion_limit` e lança `GRAPH_RECURSION_LIMIT` quando ele é atingido.

"O loop terminou" não é o mesmo que "a tarefa deu certo". A API do Claude pode parar por motivos que o harness precisa tratar de formas diferentes:

| `stop_reason` | O que o harness deve fazer |
| --- | --- |
| `end_turn` | Usar a resposta e, se a tarefa permitir, verificá-la |
| `tool_use` | Rodar as ferramentas e continuar |
| `max_tokens` | Tratar como truncada; uma chamada de ferramenta pela metade exige nova tentativa com limite maior |
| `pause_turn` | Reenviar a resposta para continuar (o loop de ferramentas no servidor pausou, por padrão depois de 10 iterações) |
| `refusal` | Mostrar a recusa ou seguir um fallback definido |
| `model_context_window_exceeded` | Tratar como truncada e reduzir o contexto |

O Agent SDK faz o mesmo em um nível mais alto: a mensagem final diz `success`, `error_max_turns`, `error_max_budget_usd` ou outro erro, e o texto do resultado só existe em caso de sucesso. Seu código deve conferir isso antes de apresentar qualquer coisa como concluída.

## Tracing

Um **trace** é o registro de uma execução: cada chamada ao modelo, cada chamada de ferramenta, argumentos, resultados, tokens, tempo e por que parou. Sem ele, depurar um agente é adivinhar.

O OpenTelemetry, o padrão aberto mais comum para telemetria de aplicações, tem convenções para IA generativa com operações como `invoke_agent`, `plan` e `execute_tool`, além de atributos para tokens de entrada, de saída e em cache. Em 14 de dezembro de 2026 elas ainda estavam marcadas como **Development** (em desenvolvimento), então espere mudanças de nomes. Capturar prompts, argumentos e resultados de ferramentas é opcional ali, e com razão: esse conteúdo pode ser grande e sensível.

No mínimo, registre o necessário para responder: o que o modelo viu, o que pediu, o que foi permitido, o que voltou, quanto custou e por que terminou?

## O que o harness decide e o modelo não

| Pergunta | Modelo | Harness |
| --- | --- | --- |
| Qual ferramenta pedir, com quais argumentos | Propõe | Oferece o cardápio, valida |
| Se a chamada é executada | Não | Permissões, hooks, sandbox, aprovação |
| Que cara tem o resultado | Não | Formata, trunca, informa erros |
| O que vai no próximo prompt | Não | Histórico, compactação, memória |
| O que persiste | Pode pedir para gravar | Armazena, carrega, expira |
| Quantos turnos e quanto dinheiro | Não | Limites |
| Qual modelo e quanto esforço de raciocínio | Não | Configuração |
| Se a execução deu certo | Afirma que sim | Confere o motivo de parada e a verificação |
| O que você pode inspecionar depois | Não | Tracing |

## Como auditar um harness

Antes de confiar trabalho de verdade a um agente, responda a estas perguntas. Se não conseguir, leia a documentação ou o código.

1. Liste as ferramentas que ele tem. Ele consegue, ao mesmo tempo, ler dados privados, ler conteúdo não confiável e enviar dados para fora?
2. Tente uma ação que ele não deveria poder fazer. Ela é bloqueada por código ou só desencorajada pelo prompt?
3. Qual é o padrão quando nenhuma regra de permissão casa?
4. Quais são os máximos de turnos, custo e tempo por ferramenta? Estão configurados ou apenas disponíveis?
5. Force uma tarefa longa. Depois da compactação, ele ainda obedece às restrições do começo?
6. O que acontece quando uma ferramenta falha, estoura o tempo ou devolve 100.000 linhas?
7. Como o sucesso é verificado: um teste, uma checagem, uma pessoa?
8. Abra o trace de uma execução que falhou. Você consegue dizer por que falhou?

Depois, compare as mudanças sobre o mesmo conjunto de tarefas. Uma mudança no harness pode alterar os resultados, assim como uma troca de modelo, e só medindo você vai saber.

## Erros comuns

- Escrever uma regra de segurança no prompt de sistema e chamar isso de permissão.
- Adicionar ferramentas a cada falha, até o modelo não conseguir escolher entre elas.
- Tratar qualquer texto final como sucesso.
- Trocar ferramentas ou modelo no meio da conversa sem levar em conta o cache perdido.
- Adicionar subagentes e camadas de planejamento antes de comprovar que um loop simples não dá conta. O conselho da Anthropic é acrescentar complexidade só quando isso melhora os resultados de forma demonstrável.

## O que ainda está em aberto

Não existe um harness melhor para tudo. A Anthropic afirma que ainda não está claro se, em trabalhos longos de programação, um agente generalista se sai melhor ou vários especializados. Parte do andaime que ajuda um modelo mais fraco pode ser desnecessária para um mais forte. Os padrões e detalhes de versão citados acima são o que a documentação dizia em 14 de dezembro de 2026, e eles mudam depressa. O que dura são as perguntas: o que ele pode ver, o que pode fazer, quem diz não, quando ele para e como você ficaria sabendo.

## Fontes

- [Building effective agents](https://www.anthropic.com/research/building-effective-agents): definição de agentes, condições de parada, simplicidade, conselho sobre quando adicionar complexidade.
- [How tool use works](https://platform.claude.com/docs/en/agents-and-tools/tool-use/how-tool-use-works): o contrato das ferramentas e o loop do lado do cliente.
- [Stop reasons and fallback](https://platform.claude.com/docs/en/build-with-claude/handling-stop-reasons): valores de stop reason, chamadas de ferramenta truncadas, o padrão de 10 iterações para ferramentas no servidor.
- [How the agent loop works](https://code.claude.com/docs/en/agent-sdk/agent-loop): execução paralela, limites de turnos e orçamento, compactação, subtipos de resultado.
- [Configure permissions](https://code.claude.com/docs/en/permissions): ordem das regras e aplicação fora do modelo.
- [Unrolling the Codex agent loop](https://openai.com/index/unrolling-the-codex-agent-loop/): o loop do Codex, a ferramenta de plano, o alcance do sandbox, o limite de 32 KiB, o bug de cache, a compactação.
- [Effective context engineering for AI agents](https://www.anthropic.com/research/effective-context-engineering-for-ai-agents): context rot, compactação, busca just-in-time, notas, subagentes.
- [Effective harnesses for long-running agents](https://www.anthropic.com/research/effective-harnesses-for-long-running-agents): falhas entre sessões e a abordagem da lista de funcionalidades.
- [Writing effective tools for agents](https://www.anthropic.com/research/writing-tools-for-agents): escolha de ferramentas, limites de resposta, mensagens de erro.
- [Deep Agents overview](https://docs.langchain.com/oss/python/deepagents/overview): planejamento opcional, skills, semântica das permissões de arquivos.
- [GRAPH_RECURSION_LIMIT](https://docs.langchain.com/oss/python/langgraph/errors/GRAPH_RECURSION_LIMIT): o limite de passos do LangGraph.
- [MCP specification: Tools](https://modelcontextprotocol.io/specification/2026-07-28/server/tools): ordem determinística, erros de execução, anotações não confiáveis, pessoa no circuito.
- [The lethal trifecta for AI agents](https://simonwillison.net/2025/Jun/16/the-lethal-trifecta/): prompt injection e a combinação perigosa de capacidades.
- [Semantic conventions for GenAI agent spans](https://github.com/open-telemetry/semantic-conventions-genai/blob/main/docs/gen-ai/gen-ai-agent-spans.md): spans de agente e de planejamento, status Development.
- [Semantic conventions for GenAI client spans](https://github.com/open-telemetry/semantic-conventions-genai/blob/main/docs/gen-ai/gen-ai-spans.md): execução de ferramentas, atributos de tokens, captura opcional de conteúdo.
