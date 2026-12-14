Você criou um assistente e ele é útil até alguém perguntar sobre algo que ele não alcança: o sistema de chamados, o banco de dados, o drive compartilhado. Aí você escreve uma função, descreve para o modelo e coloca no ar. Depois uma segunda aplicação precisa do mesmo acesso, depois uma terceira, e cada uma fica com a própria cópia do código de cola, o próprio tratamento de credenciais e os próprios bugs.

O Model Context Protocol (MCP) é uma tentativa de escrever essa cola uma vez só. Este artigo explica o que ele é, como as peças se encaixam, o que mudou na versão atual da especificação e quando é melhor passar sem ele. Os dados sobre versões e adoção valem para 14 de dezembro de 2026.

## O problema que o MCP resolve

Um modelo de linguagem só produz saída. Para ler os seus dados ou agir nos seus sistemas, a aplicação em volta precisa oferecer **ferramentas** (tools): funções com nome, descrição e um schema dos argumentos. O modelo pede uma chamada, o seu código executa e devolve o resultado. Isso se chama **function calling** ou tool use.

Function calling funciona bem. O que ele não traz é um jeito comum de empacotar uma integração. Se você tem quatro aplicações de IA e seis sistemas internos, construir cada par na mão dá até 24 integrações. Com um protocolo comum, você escreve seis servidores e ensina o protocolo uma vez a cada uma das quatro aplicações: dez trabalhos. Os números são só uma ilustração, mas esse é o argumento que [a Anthropic usou ao abrir o código do MCP em novembro de 2024](https://www.anthropic.com/news/model-context-protocol): cada nova fonte de dados exigia a própria implementação sob medida.

O MCP é, portanto, um protocolo aberto entre uma aplicação de IA e um programa que oferece a ela dados e ações. A ideia vem do Language Server Protocol, que permitiu que uma integração de linguagem de programação funcionasse em muitos editores de código.

Vale deixar claro o que o MCP não é. Ele não substitui o function calling: o modelo continua escolhendo ferramentas do mesmo jeito. Ele não diz como a sua aplicação deve usar o modelo nem como gerenciar o contexto. Ele padroniza a descoberta e a execução do outro lado da chamada.

## Hosts, clients e servers

A [arquitetura](https://modelcontextprotocol.io/docs/learn/architecture) tem três papéis:

| Papel | O que é | Exemplo |
| --- | --- | --- |
| Host | A aplicação de IA que a pessoa usa e que coordena tudo | Um editor de código, um app de chat, o seu agente |
| Client | Um componente dentro do host que conversa com um servidor | Um para cada servidor conectado |
| Server | Um programa que fornece dados e ações | Um servidor de sistema de arquivos, um de issues |

Um host ligado a três servidores roda três clients. "Servidor" descreve o papel, não o lugar: pode ser um processo no seu notebook ou um serviço na internet.

As mensagens usam **JSON-RPC 2.0**, uma convenção simples para chamar um método enviando um objeto JSON com o nome do método, os parâmetros e um ID.

O fluxo de um turno típico é:

1. O client pergunta ao servidor o que ele oferece, por exemplo com `tools/list`.
2. O host entrega essas definições de ferramentas ao modelo, junto com as dos outros servidores.
3. O modelo pede para chamar uma.
4. O host encaminha a chamada ao client certo, que envia `tools/call`.
5. O resultado volta para a conversa.

Repare onde as decisões ficam. É o host que escolhe quais servidores conectar, quais ferramentas o modelo enxerga e se uma chamada precisa da sua aprovação.

## Tools, resources e prompts

Um servidor pode oferecer [três tipos de coisas](https://modelcontextprotocol.io/specification/2026-07-28/server). A diferença mais útil entre elas é quem decide quando usar.

| Primitiva | Quem controla | Para que serve | Exemplo |
| --- | --- | --- | --- |
| Tools | O modelo | Ações e consultas | Abrir uma issue, fazer uma busca |
| Resources | A aplicação | Dados anexados como contexto | Um arquivo, o schema de um banco |
| Prompts | O usuário | Modelos de texto reutilizáveis, chamados de propósito | Um comando com barra, uma opção de menu |

Na prática, as tools carregam a maior parte do peso, e o suporte às outras duas varia. O [conector MCP da API do Claude](https://platform.claude.com/docs/en/agents-and-tools/mcp-connector), por exemplo, hoje só suporta chamadas de ferramentas. Antes de projetar algo em cima de resources ou prompts, confirme que os hosts que importam para você usam isso.

Um servidor também pode pedir algo ao usuário no meio de uma operação, como uma confirmação ou um valor que faltou. Isso se chama **elicitation**, e de novo o client precisa suportar.

### Um servidor pequeno

Com o [SDK oficial de Python](https://github.com/modelcontextprotocol/python-sdk) (versão 2, Python 3.11 ou superior), um servidor com uma ferramenta e um recurso fica assim:

```python
from mcp.server import MCPServer

mcp = MCPServer("Demo")


@mcp.tool()
def add(a: int, b: int) -> int:
    """Add two numbers."""
    return a + b


@mcp.resource("greeting://{name}")
def greeting(name: str) -> str:
    """Greet someone by name."""
    return f"Hello, {name}!"
```

Instale com `uv add "mcp[cli]"` e teste no MCP Inspector, uma ferramenta de depuração, com `uv run mcp dev server.py`. Você não escreve JSON Schema à mão: os type hints viram o schema e a docstring vira a descrição. É essa descrição que o modelo lê para decidir se chama a ferramenta, então escreva para o modelo: diga o que ela faz, quando usar e o que devolve.

## Transportes

O **transporte** é como as mensagens viajam. A [especificação define dois](https://modelcontextprotocol.io/specification/2026-07-28/basic/transports):

- **stdio**: o client inicia o servidor como um subprocesso e os dois trocam uma mensagem JSON por linha pela entrada e saída padrão. Bom para ferramentas locais: sem rede, sem portas.
- **Streamable HTTP**: cada mensagem é um POST HTTP para um único endpoint, e a resposta vem como um objeto JSON ou como um fluxo de server-sent events. É o transporte para servidores remotos usados por muita gente, normalmente protegidos com OAuth.

O transporte antigo, HTTP+SSE, está obsoleto (deprecated), então não comece nada novo com ele. Transportes próprios são permitidos.

## Em que pé está a especificação

As versões do MCP são datas. A atual é a [`2026-07-28`](https://blog.modelcontextprotocol.io/posts/2026-07-28/), e é o tipo de versão que quebra coisas.

### O protocolo passou a ser stateless

As versões anteriores abriam uma sessão com um handshake (`initialize`) e, em HTTP, a acompanhavam com o cabeçalho `Mcp-Session-Id`. Os dois sumiram. Agora cada requisição leva a versão do protocolo e as capacidades do client em um campo `_meta`, de modo que qualquer instância do servidor atrás de um balanceador de carga comum pode responder. Uma chamada de ferramenta por HTTP, resumida, fica assim:

```http
POST /mcp HTTP/1.1
MCP-Protocol-Version: 2026-07-28
Mcp-Method: tools/call
Mcp-Name: add

{"jsonrpc":"2.0","id":1,"method":"tools/call",
 "params":{"name":"add","arguments":{"a":1,"b":2},
  "_meta":{"io.modelcontextprotocol/protocolVersion":"2026-07-28",
           "io.modelcontextprotocol/clientCapabilities":{}}}}
```

O [changelog](https://modelcontextprotocol.io/specification/2026-07-28/changelog) traz consequências que vale planejar:

- Um servidor que precisa de memória entre chamadas (um carrinho de compras, um navegador aberto) tem de devolver um identificador explícito, um **handle**, que o modelo repassa como argumento. Trate-o como um nome, não como prova de permissão: confira a autorização em toda chamada.
- Se o fluxo de resposta cai, a requisição em andamento se perde, e o client precisa enviá-la de novo como uma nova. Meu conselho: deixe seguras para repetir as ferramentas que gravam ou cobram.
- Os resultados de listagem agora trazem dicas de cache (`ttlMs` e `cacheScope`), e os cabeçalhos `Mcp-Method` e `Mcp-Name` permitem que gateways roteiem e filtrem sem ler o corpo.

Se você mantém código escrito para uma versão antiga, leia as notas de compatibilidade antes de atualizar.

### O que ficou obsoleto e o que saiu do núcleo

Três recursos estão obsoletos: **Roots** (o client informava ao servidor quais pastas podia usar), **Sampling** (o servidor pedia ao modelo do client que gerasse texto) e o **Logging** pelo protocolo. Eles ainda funcionam, com um prazo de pelo menos doze meses até a remoção, mas código novo não deve usá-los.

O trabalho de longa duração foi para uma extensão oficial chamada **Tasks**: o servidor devolve um handle e o client volta depois para buscar o resultado. Extensões são opcionais e os dois lados precisam declarar suporte. Há outras, como MCP Apps (interfaces interativas dentro da conversa) e opções de autorização para máquinas e empresas. O suporte não é uniforme entre os clients, então consulte a [matriz de suporte](https://modelcontextprotocol.io/extensions/client-matrix).

### O que vem a seguir

O projeto passou a planejar [duas versões por ano](https://blog.modelcontextprotocol.io/posts/mcp-release-cycle/), no fim de março e de setembro, e a próxima está prevista para 30 de março de 2027. O [roadmap](https://modelcontextprotocol.io/development/roadmap) coloca como prioridades eventos iniciados pelo servidor, HTTP sobre stdio e identidade para agentes. O próprio documento avisa que são intenções, não promessas.

## Adoção

O MCP já não é o experimento de um único fornecedor. Em dezembro de 2025 a Anthropic o [doou à Agentic AI Foundation](https://www.anthropic.com/news/donating-the-model-context-protocol-and-establishing-of-the-agentic-ai-foundation), ligada à Linux Foundation e cofundada com a Block e a OpenAI. Na época, informou mais de 10.000 servidores públicos ativos e adoção por ChatGPT, Cursor, Gemini, Microsoft Copilot e Visual Studio Code, entre outros.

Em setembro de 2026 a [fundação informou](https://www.linuxfoundation.org/press/agentic-ai-foundation-launches-mcpa-certification-to-validate-mcp-expertise) que os downloads mensais dos SDKs da categoria principal (Tier 1) se aproximavam de meio bilhão. O número de dezembro era de 97 milhões por mês, mas contava só Python e TypeScript, então os dois não são diretamente comparáveis. E download não é usuário, porque builds automatizados inflam o número.

Os fornecedores de modelos conectam servidores remotos direto pelas APIs. A [Responses API da OpenAI](https://developers.openai.com/api/docs/guides/tools-connectors-mcp) tem um tipo de ferramenta `mcp` que, por padrão, pede a sua aprovação antes de compartilhar dados com o servidor. A API do Claude tem o conector citado acima, que exige um servidor acessível por HTTP público e não se conecta a um servidor local via stdio.

## Os custos que aparecem depois

### Contexto

Cada definição de ferramenta exposta ocupa espaço no contexto do modelo, e você paga por isso em tokens. A equipe de engenharia da Anthropic [escreveu em novembro de 2025](https://www.anthropic.com/engineering/code-execution-with-mcp) que a maioria dos clients carregava todas as definições de uma vez, e que com milhares de ferramentas um agente pode processar centenas de milhares de tokens antes de ler o pedido. No exemplo deles, em que o agente escreve código que carrega só o necessário, o consumo caiu de 150.000 tokens para 2.000. É um exemplo, não um benchmark, e rodar código escrito pelo modelo exige um sandbox.

Medidas mais simples vêm primeiro: conecte menos servidores, libere só as ferramentas necessárias e use a busca de ferramentas sob demanda se o seu host tiver.

### Segurança

As descrições das ferramentas de um servidor entram no contexto do modelo. Um servidor malicioso pode esconder instruções ali, um ataque chamado **tool poisoning**. O [benchmark MCPTox](https://arxiv.org/abs/2508.14925) montou 1.348 casos de teste em 45 servidores reais e os executou contra 20 configurações de agentes. A maior taxa de sucesso dos ataques foi de 72,8%, modelos mais capazes muitas vezes eram mais vulneráveis e as recusas foram raras (menos de 3% mesmo no modelo que mais recusou). Os modelos testados são mais antigos que os de hoje, então leia os números como prova de que o risco é real, não como a taxa atual.

O protocolo não consegue garantir segurança sozinho. Antes de conectar um servidor:

- **Saiba quem o opera.** Um servidor local roda com os mesmos privilégios do seu client. Leia o comando exato de inicialização e isole-o em sandbox quando puder.
- **Leia as definições das ferramentas**, não só os nomes. O servidor pode mudá-las depois, então fixe a lista ou revise as mudanças se a plataforma permitir.
- **Mantenha uma pessoa no circuito** para tudo que grava, apaga, gasta ou envia. A especificação recomenda isso.
- **Dê permissões estreitas.** Não comece com um token que pode tudo.
- **Trate resultados de ferramentas como dados não confiáveis.** Uma página web ou um comentário em um chamado também pode carregar instruções.
- Se você escreve um servidor, **não repasse o token do client** para outra API. As [boas práticas de segurança](https://modelcontextprotocol.io/docs/tutorials/security/security_best_practices) chamam isso de antipadrão.

## Quando function calling puro basta

Esta é a mesma capacidade `add` como uma ferramenta comum da [API do Claude](https://platform.claude.com/docs/en/agents-and-tools/tool-use/overview), sem protocolo nenhum:

```python
def add(a: int, b: int) -> int:
    return a + b


tools = [
    {
        "name": "add",
        "description": "Add two numbers.",
        "input_schema": {
            "type": "object",
            "properties": {
                "a": {"type": "integer"},
                "b": {"type": "integer"},
            },
            "required": ["a", "b"],
        },
    }
]
# Passe `tools` ao modelo; quando ele pedir "add", chame add(**block.input).
```

Sem segundo processo, sem transporte, sem autenticação extra, e o depurador passa direto por tudo.

| Situação | Melhor escolha |
| --- | --- |
| Uma aplicação, poucas ferramentas, um time | Function calling |
| As ferramentas precisam do estado em memória da aplicação | Function calling |
| Protótipo para descobrir se ferramentas ajudam | Function calling |
| A mesma integração usada por várias aplicações | MCP |
| Você quer que usuários de hosts que você não controla usem o seu produto | MCP |
| Usuários da sua aplicação devem plugar as próprias integrações | MCP |
| Outro time é dono do sistema e pode publicar um servidor para ele | MCP |

Três erros comuns:

1. **Embrulhar toda função interna em um servidor** porque parece o jeito moderno. Você ganha um deploy e um ponto de falha sem nenhum segundo consumidor.
2. **Espelhar uma API REST inteira como ferramentas.** O modelo recebe dezenas de opções quase iguais e você paga por todas. Desenhe ferramentas em torno de tarefas, como "buscar os pedidos em aberto do cliente".
3. **Supor que qualquer servidor MCP funciona por completo em qualquer host.** Versão, transporte, primitivas e extensões precisam combinar.

Você não precisa decidir para sempre. Mantenha a lógica de negócio em funções comuns, com tipos e descrições claras. Ofereça-as hoje como ferramentas diretas e, quando surgir um segundo consumidor, coloque um servidor MCP fino em volta das mesmas funções.

## O que fazer agora

Se você usa ferramentas de IA: conecte um servidor em que confia a algo somente de leitura, observe quais chamadas ele faz e só então libere escrita.

Se você desenvolve: liste quem consumiria a sua integração. Se a resposta for "só esta aplicação", use function calling e siga em frente. Se houver dois ou mais consumidores, ou se você não tiver como saber quais serão, escreva um servidor MCP, mire na `2026-07-28`, comece com poucas ferramentas de leitura e teste em todos os hosts que prometer suportar.

## Fontes

- [Specification 2026-07-28: Server features](https://modelcontextprotocol.io/specification/2026-07-28/server): tools, resources e prompts e quem controla cada um.
- [Architecture overview](https://modelcontextprotocol.io/docs/learn/architecture): hosts, clients, servers, JSON-RPC, descoberta e o fluxo de uma chamada.
- [Specification 2026-07-28: Transports](https://modelcontextprotocol.io/specification/2026-07-28/basic/transports): stdio, Streamable HTTP e transportes próprios.
- [Specification 2026-07-28: Tools](https://modelcontextprotocol.io/specification/2026-07-28/server/tools): handles de estado, aprovação humana e requisitos de segurança.
- [Specification 2026-07-28: Key changes](https://modelcontextprotocol.io/specification/2026-07-28/changelog): protocolo stateless, itens obsoletos, Tasks e campos de cache.
- [The 2026-07-28 Specification](https://blog.modelcontextprotocol.io/posts/2026-07-28/): visão geral da versão, cabeçalhos, extensões e prazo de remoção.
- [A More Predictable Release Cycle for MCP](https://blog.modelcontextprotocol.io/posts/mcp-release-cycle/): o calendário de versões e a meta de 30 de março de 2027.
- [MCP Roadmap](https://modelcontextprotocol.io/development/roadmap): prioridades das próximas versões.
- [Extension Support Matrix](https://modelcontextprotocol.io/extensions/client-matrix): as extensões oficiais e o suporte desigual entre clients.
- [Security Best Practices](https://modelcontextprotocol.io/docs/tutorials/security/security_best_practices): riscos de servidores locais, repasse de token e escopos mínimos.
- [MCP Python SDK](https://github.com/modelcontextprotocol/python-sdk): o exemplo de servidor, a instalação e os requisitos.
- [Introducing the Model Context Protocol](https://www.anthropic.com/news/model-context-protocol): a data de lançamento e o problema original.
- [Donating the Model Context Protocol](https://www.anthropic.com/news/donating-the-model-context-protocol-and-establishing-of-the-agentic-ai-foundation): governança e números de adoção de dezembro de 2025.
- [AAIF Launches MCPA Certification](https://www.linuxfoundation.org/press/agentic-ai-foundation-launches-mcpa-certification-to-validate-mcp-expertise): números de download dos SDKs em setembro de 2026.
- [Code execution with MCP](https://www.anthropic.com/engineering/code-execution-with-mcp): o custo de contexto das definições e o exemplo de tokens.
- [MCPTox: A Benchmark for Tool Poisoning Attack](https://arxiv.org/abs/2508.14925): casos de teste de tool poisoning e taxas de sucesso.
- [Claude API: Tool use](https://platform.claude.com/docs/en/agents-and-tools/tool-use/overview): como funciona o function calling e o formato das definições.
- [Claude API: MCP connector](https://platform.claude.com/docs/en/agents-and-tools/mcp-connector): limites do conector e listas de ferramentas que mudam.
- [OpenAI API: MCP servers](https://developers.openai.com/api/docs/guides/tools-connectors-mcp): o tipo de ferramenta `mcp` e a aprovação por padrão.
