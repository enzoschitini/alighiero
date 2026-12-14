Seu agente foi bem nos dez primeiros passos. No passo quarenta, ele relê o mesmo arquivo, esquece uma restrição que você deu no começo e responde com base em um resultado de busca que deveria ter ignorado. A janela de contexto nem chegou a encher. Uma janela maior provavelmente também não teria resolvido.

A janela de contexto é tudo o que o modelo recebe quando produz uma resposta: instruções, descrições de ferramentas, histórico da conversa, documentos e resultados de ferramentas. Ela é medida em tokens, que são pedaços de texto, muitas vezes menores que uma palavra. Engenharia de contexto (context engineering) é o trabalho de decidir, a cada chamada ao modelo, quais tokens merecem estar ali. O time de IA aplicada da Anthropic descreve o objetivo como encontrar o menor conjunto possível de tokens com alto sinal que torne mais provável o resultado desejado.

## Por que mais contexto pode piorar as respostas

### A posição pode pesar

Em 2023, Nelson Liu e colegas publicaram "Lost in the Middle". Eles testaram resposta a perguntas sobre vários documentos e recuperação de pares chave-valor, mudando o lugar da informação relevante dentro da entrada. O desempenho costumava ser melhor quando ela estava no começo ou no fim e caía de forma significativa quando ficava no meio, mesmo em modelos feitos para contextos longos.

### O comprimento pesa por si só

Em julho de 2025, a Chroma publicou "Context Rot", um estudo com 18 modelos da Anthropic, OpenAI, Google e Alibaba. Os autores mantiveram a tarefa fixa e mudaram só o tamanho da entrada. Principais achados:

- O desempenho caiu de forma consistente conforme a entrada crescia, até em tarefas simples.
- Quanto menos a pergunta se parecia com a frase que continha a resposta, mais rápida era a queda.
- Distratores (texto sobre o mesmo assunto que não responde à pergunta) atrapalham. Um único já piorava o resultado, e o efeito aumentava com o tamanho da entrada.
- Curiosamente, os modelos se saíam melhor quando as frases do texto de preenchimento estavam embaralhadas do que quando o texto tinha sequência lógica. Os autores não explicam o motivo.
- Em um benchmark de memória de conversas, todos os modelos foram muito melhores com um prompt focado, de cerca de 300 tokens só com os trechos relevantes, do que com o histórico completo, de cerca de 113.000 tokens.

Um detalhe deve impedir que você transforme isso em lei: no experimento da agulha no palheiro da Chroma (achar uma frase plantada em um texto longo), a posição dessa frase não fez diferença notável em 11 posições testadas. O efeito da posição depende da tarefa e do modelo.

### O que fazer com a posição, mesmo assim

O guia de prompts da Anthropic para o Claude recomenda, em entradas de 20.000 tokens ou mais, colocar os documentos longos perto do topo e a pergunta e as instruções depois deles. Também sugere envolver cada documento em tags com a sua origem e pedir que o modelo cite os trechos relevantes antes de fazer a tarefa. Trate isso como um bom ponto de partida para esses modelos e teste no seu.

## Decida o que entra

Um teste útil para cada bloco de texto é perguntar: o que daria errado se eu o tirasse? Se você não souber responder, tire e meça.

| Componente | Mantenha | Deixe de fora |
| --- | --- | --- |
| System prompt | Objetivo, restrições, formato de saída, heurísticas para decisões de julgamento | Roteiros longos de se-isso-então-aquilo, regras para casos que você nunca observou |
| Ferramentas | Um conjunto pequeno, em que uma pessoa sabe qual usar | Ferramentas sobrepostas, um wrapper para cada endpoint da API |
| Exemplos | Poucos, variados e representativos | Uma lista longa de casos de borda |
| Documentos recuperados | Os trechos que importam para o passo atual | Arquivos inteiros "por via das dúvidas", quase duplicatas, versões antigas |
| Histórico | Decisões, problemas em aberto, turnos recentes | Resultados brutos de chamadas antigas que já foram usados |

A Anthropic alerta para duas falhas opostas em system prompts: lógica rígida e frágil escrita na mão, de um lado, e conselhos vagos que presumem um contexto compartilhado, do outro. Mínimo não quer dizer curto. O modelo precisa de informação suficiente para se comportar como você espera. Comece enxuto e acrescente instruções para as falhas que de fato aparecerem.

## Definições de ferramentas também são contexto

Cada ferramenta conectada custa tokens antes da primeira mensagem do usuário. Em um texto de novembro de 2025, a Anthropic descreveu um ambiente com cinco servidores MCP (o Model Context Protocol é um padrão para conectar ferramentas a modelos): 58 ferramentas ocupavam cerca de 55.000 tokens. A empresa diz já ter visto definições chegarem a 134.000 tokens antes de otimização.

Uma saída é carregar ferramentas sob demanda. No exemplo da Anthropic, uma ferramenta que busca no catálogo de ferramentas reduziu o contexto gasto antes de qualquer trabalho de cerca de 77.000 para cerca de 8.700 tokens. O preço é um passo a mais de busca.

Existe uma tensão aqui. O time do agente Manus desaconselha adicionar ou remover ferramentas no meio de uma tarefa: as definições ficam perto do início do prompt, então mudá-las invalida o cache (o reaproveitamento, pelo provedor, de um começo de prompt já processado), e turnos antigos podem citar ferramentas que não existem mais. A Anthropic afirma que a sua busca de ferramentas preserva o cache porque as ferramentas adiadas não fazem parte do prompt inicial. Se você montar o seu próprio carregamento dinâmico, verifique em qual das duas situações está.

## Deixe as saídas das ferramentas pequenas

Em um agente, resultados de ferramentas se acumulam rápido, e uma chamada descuidada pode despejar um log ou uma tabela inteira na janela. O guia da Anthropic sobre escrita de ferramentas sugere:

- Paginação, seleção de intervalos, filtros e truncamento, com valores padrão sensatos. O Claude Code limita por padrão as respostas de ferramentas a 25.000 tokens.
- Uma ferramenta de busca em vez de uma de listagem: `search_logs`, que devolve as linhas encontradas com um pouco do entorno, e não `read_logs`.
- Nomes legíveis em vez de identificadores obscuros, descartando campos técnicos que o modelo não vai usar.
- Uma opção `response_format` com modos conciso e detalhado. No exemplo deles com Slack, a resposta detalhada tinha 206 tokens e a concisa, 72.
- Uma mensagem de truncamento ou de erro que diga o que fazer em seguida, como usar um filtro ou um intervalo menor.

Aqui vai um wrapper pequeno que aplica a ideia a qualquer ferramenta. Ele guarda a saída completa em disco e entrega ao modelo uma prévia. Pressupõe que o agente também tenha uma ferramenta para buscar ou ler partes de um arquivo.

```python
import hashlib
from pathlib import Path

MAX_CHARS = 8_000  # valor provisório: ajuste com a sua própria avaliação
SPILL_DIR = Path("tool_outputs")


def fit_for_context(tool_name: str, output: str) -> str:
    """Devolve saídas pequenas como estão; salva as grandes e devolve uma prévia."""
    if len(output) <= MAX_CHARS:
        return output
    SPILL_DIR.mkdir(exist_ok=True)
    digest = hashlib.sha256(output.encode("utf-8")).hexdigest()[:12]
    path = SPILL_DIR / f"{tool_name}-{digest}.txt"
    path.write_text(output, encoding="utf-8")
    half = MAX_CHARS // 2
    omitted = len(output) - 2 * half
    return (
        f"{output[:half]}\n\n"
        f"[{omitted} characters omitted. Full output saved to {path}. "
        "Search it or read a line range instead of loading it all.]\n\n"
        f"{output[-half:]}"
    )
```

## Busque a informação na hora em que ela é necessária

O padrão tradicional de RAG (geração aumentada por recuperação) é buscar antes de o modelo rodar e colar os melhores trechos no prompt. A alternativa é a recuperação sob demanda (just-in-time): o agente guarda referências leves, como caminhos de arquivos, consultas salvas e links, e carrega o conteúdo por meio de ferramentas quando um passo pede.

A Anthropic descreve o Claude Code fazendo isso em análise de dados: ele escreve consultas direcionadas e usa comandos como `head` e `tail` sem nunca carregar os dados completos. Nomes e pastas também dizem ao agente para que serve um arquivo.

Há custos. Explorar durante a execução é mais lento do que usar resultados pré-calculados, e um agente sem boas ferramentas e orientação pode gastar contexto correndo atrás de becos sem saída. Um modelo híbrido costuma funcionar: coloque de início as poucas coisas que toda tarefa precisa (convenções do projeto, objetivo do usuário) e deixe o agente encontrar o resto.

## Conduza execuções longas

Três técnicas ajudam quando a tarefa dura mais do que uma janela confortável comporta: remover ou resumir conteúdo antigo, anotar fora da janela e dividir o trabalho.

### Primeiro, limpe resultados antigos de ferramentas

Depois que um resultado de vinte passos atrás foi usado, o agente raramente precisa do texto bruto de novo. A Anthropic chama essa limpeza de uma das formas mais seguras e leves de compactação.

A API do Claude oferece isso como context editing, em beta na data deste texto (dezembro de 2026). Por padrão, a limpeza começa quando a entrada passa de 100.000 tokens, mantém os 3 pares mais recentes de chamada e resultado e troca os resultados mais antigos por um marcador, deixando as chamadas visíveis. A limpeza invalida o prefixo em cache, por isso a opção `clear_at_least` permite exigir que se remova uma quantidade de tokens que compense.

Você pode fazer o mesmo no seu próprio loop. Esta versão pressupõe que cada resultado de ferramenta é uma mensagem com o papel `tool`; adapte ao formato do seu provedor.

```python
def mask_old_tool_results(messages: list[dict], keep_last: int = 10) -> list[dict]:
    tool_positions = [i for i, m in enumerate(messages) if m["role"] == "tool"]
    old = set(tool_positions[:-keep_last] if keep_last else tool_positions)
    return [
        {**m, "content": "[old tool result removed; call the tool again if needed]"}
        if i in old else m
        for i, m in enumerate(messages)
    ]
```

### Resuma com cuidado

Compactação, no sentido estrito, é trocar os turnos antigos por um resumo escrito por um modelo e seguir a partir dele. Segundo a Anthropic, o Claude Code preserva decisões de arquitetura, bugs não resolvidos e detalhes de implementação, e descarta saídas redundantes. O conselho deles para escrever o prompt de resumo: primeiro garanta que ele capture tudo o que é relevante em execuções reais do agente, depois corte o que sobra. Um detalhe que parece pequeno agora pode pesar mais tarde.

Resumos não são automaticamente melhores que a simples remoção. Um estudo de 2025 de pesquisadores da JetBrains e coautores, "The Complexity Trap", comparou os dois no SWE-bench Verified, um benchmark de tarefas de engenharia de software, com cinco configurações de modelos:

- Mascarar observações antigas (saídas de ferramentas, conteúdo de arquivos) reduziu o custo em cerca de metade em relação a deixar o contexto crescer, igualando ou superando por pouco a taxa de resolução dos resumos feitos por LLM.
- Com o Qwen3-Coder 480B, a taxa de resolução foi de 53,4% sem gestão nenhuma, 54,8% com mascaramento e 53,8% com resumos. O custo por tarefa foi de 1,29, 0,61 e 0,64 dólar.
- Os resumos às vezes faziam o agente rodar por mais tempo. Com o Gemini 2.5 Flash, a média foi de 52 turnos, contra 44 com mascaramento.
- Nem sempre saiu de graça. Com o Gemini 2.5 Flash em modo de raciocínio (thinking), a taxa de resolução caiu de 40,4% com contexto completo para 36,4% com mascaramento e 31,4% com resumos.
- A quantidade de observações recentes a manter precisou ser ajustada para cada framework de agente.

Os resultados valem para agentes de código, em que a saída das ferramentas domina a janela. Uma conversa longa com uma pessoa é outro caso.

A Anthropic divulga números próprios sobre a limpeza: em uma avaliação interna de busca agêntica, o context editing melhorou o desempenho em 29%, e em 39% quando combinado com uma ferramenta de memória. Em uma avaliação de busca na web com 100 turnos, reduziu o consumo de tokens em 84%. São testes do próprio fornecedor, que você não consegue reproduzir; leia como motivo para experimentar, não como previsão.

### Anote fora da janela

Tomar notas significa o agente gravar o estado importante em um arquivo e relê-lo depois. Um modelo simples:

```markdown
# Task notes
## Goal and hard constraints
## Decisions made (and why)
## Done
## Next step
## Open problems
## Useful references (paths, URLs, queries)
```

Alguns padrões tirados da prática:

- Para trabalhos espalhados por muitas sessões, a Anthropic fez os agentes manterem um arquivo de progresso e fazerem commits no git, e acompanhou as funcionalidades em um arquivo JSON, que o modelo tinha menos chance de sobrescrever por engano do que um Markdown.
- O Manus reescreve um arquivo de tarefas enquanto trabalha. Além de guardar o estado, isso repete os objetivos no fim do contexto, onde é menos provável que se percam.
- Faça com que a remoção seja reversível. O Manus só descarta o conteúdo de uma página se a URL ficar, ou de um documento se o caminho ficar.

As notas também são um lugar onde as coisas podem dar errado. Se você implementar uma ferramenta de memória, a documentação da Anthropic pede que caminhos que escapem do diretório de memória sejam bloqueados, e sugere filtrar dados sensíveis, limitar o tamanho dos arquivos e expirar entradas antigas.

### Divida o trabalho

Um subagente é uma segunda cadeia de chamadas ao modelo, com a sua própria janela limpa. Ele lê dezenas de páginas ou arquivos e devolve só um resultado condensado, muitas vezes de 1.000 a 2.000 tokens na descrição da Anthropic. O agente principal nunca vê o ruído.

O custo é real: nos dados da Anthropic, agentes usavam cerca de 4 vezes mais tokens que chats, e sistemas multiagente, cerca de 15 vezes mais. Compensa em tarefas que se dividem em partes independentes, como pesquisas amplas. Encaixa mal quando todas as partes precisam do mesmo contexto ou dependem muito umas das outras, o que, segundo a empresa, vale para boa parte do trabalho de programação.

## Não limpe demais

Dois hábitos podem sair pela culatra.

**Reescrever o começo do prompt.** O Manus relata uma proporção média de tokens de entrada para saída de cerca de 100 para 1 e cita (julho de 2025) preços do Claude Sonnet de 0,30 dólar por milhão de tokens de entrada em cache contra 3 dólares sem cache. Um timestamp com segundos no topo do system prompt já basta para quebrar o reaproveitamento. Mantenha o prefixo estável e acrescente no final. Limpar conteúdo antigo quebra isso de propósito, então faça em lotes que compensem.

**Apagar os erros.** O Manus mantém no contexto as ações que falharam e as mensagens de erro, porque o modelo as usa para não repetir o engano. Comprima um erro se ele for enorme, mas não finja que não aconteceu.

## Um checklist prático

1. Registre o que o modelo de fato recebe em cada chamada, com a contagem de tokens por componente.
2. Monte um conjunto pequeno de tarefas reais com resultado verificável antes de mudar qualquer coisa.
3. Releia o system prompt e apague o que nenhuma falha observada justifica.
4. Conte os tokens que as definições de ferramentas ocupam. Una as que se sobrepõem ou carregue sob demanda.
5. Dê a cada ferramenta um limite padrão, filtros e uma mensagem de truncamento útil.
6. Guarde referências (caminhos, IDs, URLs) em vez do conteúdo completo quando o agente puder recarregá-lo.
7. Limpe resultados antigos de ferramentas antes de partir para resumos.
8. Se resumir, confira em execuções reais se restrições, decisões e problemas em aberto sobrevivem.
9. Em tarefas longas, exija um arquivo de notas que permita a um agente começando do zero continuar.
10. Mantenha o prefixo do prompt estável e acompanhe a taxa de acerto do cache.
11. Depois de cada mudança, rode as tarefas de novo e compare taxa de sucesso, custo e número de turnos.

## O que não sabemos

Os estudos acima testaram modelos específicos em tarefas específicas, e vários desses modelos já foram sucedidos por outros mais novos. A direção (texto irrelevante não sai de graça) está bem sustentada; o ponto em que o seu modelo começa a piorar só a sua própria avaliação pode dizer. Não existe tamanho seguro, limite de compactação ou número de turnos a manter que valha para todos. Até a causa da degradação está em aberto: a Chroma afirma que o relatório não explica o mecanismo.

## Fontes

- [Effective context engineering for AI agents (Anthropic)](https://www.anthropic.com/engineering/effective-context-engineering-for-ai-agents): definição e princípio geral, system prompts, ferramentas, recuperação sob demanda, compactação, notas e subagentes.
- [Context Rot: How Increasing Input Tokens Impacts LLM Performance (Chroma)](https://www.trychroma.com/research/context-rot): os experimentos com 18 modelos sobre comprimento, similaridade, distratores, posição e memória de conversas, e suas limitações.
- [Lost in the Middle: How Language Models Use Long Contexts (Liu et al.)](https://arxiv.org/abs/2307.03172): o efeito do lugar onde a informação relevante está.
- [Prompting best practices (Claude Platform Docs)](https://platform.claude.com/docs/en/build-with-claude/prompt-engineering/claude-prompting-best-practices): posição de documentos, tags e citação de trechos.
- [Writing effective tools for agents (Anthropic)](https://www.anthropic.com/engineering/writing-tools-for-agents): limites de resposta, ferramentas de busca, formatos conciso e detalhado, mensagens de truncamento.
- [Introducing advanced tool use (Anthropic)](https://www.anthropic.com/engineering/advanced-tool-use): custo em tokens das definições de ferramentas e carregamento sob demanda.
- [Context editing (Claude Platform Docs)](https://platform.claude.com/docs/en/build-with-claude/context-editing): limpeza de resultados de ferramentas, valores padrão e efeitos no cache.
- [Managing context on the Claude Developer Platform](https://claude.com/blog/context-management): números de avaliações internas sobre context editing e memória.
- [The Complexity Trap (Lindenbauer et al.)](https://arxiv.org/html/2508.21433v3): mascaramento de observações comparado a resumos por LLM.
- [Context Engineering for AI Agents: Lessons from Building Manus](https://manus.im/blog/Context-Engineering-for-AI-Agents-Lessons-from-Building-Manus): estabilidade do cache, arquivos como contexto, repetição da lista de tarefas, manutenção dos erros.
- [Effective harnesses for long-running agents (Anthropic)](https://www.anthropic.com/engineering/effective-harnesses-for-long-running-agents): arquivos de progresso e listas de funcionalidades entre sessões.
- [Memory tool (Claude Platform Docs)](https://platform.claude.com/docs/en/agents-and-tools/tool-use/memory-tool): proteção de caminhos, dados sensíveis, tamanho e expiração de arquivos.
- [How we built our multi-agent research system (Anthropic)](https://www.anthropic.com/engineering/multi-agent-research-system): custo em tokens de agentes e sistemas multiagente e onde eles se encaixam.
