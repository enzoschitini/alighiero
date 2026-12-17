# tests: a camada de testes do Alighiero

Todos os testes automatizados do projeto, com pytest. Por padrão eles são **offline e sem custo**: o modelo de
linguagem, a busca na web e o vector store são trocados por dublês (`support/`). Só a pasta `live/` chama
APIs pagas, e só quando você pede.

## Os tipos de teste

A primeira pasta diz **o tipo** do teste. Dentro dela, as pastas repetem a estrutura de `src/`, então o teste
de `src/harness/streaming/` fica em `unit/harness/streaming/` (ou em `integration/streaming/`).

| Pasta | O que testa | Usa | Tempo |
|---|---|---|---|
| [unit/](unit/) | Uma peça isolada: uma função, uma classe, um parser | Nada de agente real, rede ou servidor | ~20 s no total |
| [integration/](integration/) | Várias peças reais juntas | Agente real (`create_deep_agent`), storage em disco temporário, servidor HTTP em localhost; só o modelo e os serviços externos são falsos | ~1 min |
| [architecture/](architecture/) | Regras do repositório, não comportamento | Lê o código e os arquivos do projeto | segundos |
| [smoke/](smoke/) | "Liga e não explode": a interface inteira abre sem erro | DOM falso + dados sintéticos | ~2 min |
| [live/](live/) | O sistema com o modelo **de verdade** | Chaves do `.env`, **custa dinheiro** | depende do provedor |
| [support/](support/) | **Não são testes**: dublês e utilitários que os testes usam | | |

A ideia é a pirâmide: muitos testes unitários (rápidos, apontam o defeito exato), alguns de integração
(pegam peças que não se encaixam) e poucos `live` (pegam o que só o mundo real mostra: chave inválida,
modelo renomeado, parâmetro recusado).

## Comandos

Rode sempre da raiz do repositório.

```bash
uv run python -m pytest                          # tudo, menos live (≈ 4 min)
uv run python -m pytest -m "not slow"            # sem os mais lentos (≈ 2 min)
uv run python -m pytest tests/unit               # só unitários: rode a cada alteração
uv run python -m pytest tests/integration/agents # uma pasta
uv run python -m pytest tests/unit/harness/model/test_pricing.py -k cache   # um arquivo, filtrando pelo nome
uv run python -m pytest -m live                  # API real, COM CUSTO (precisa do .env)
uv run python -m pytest --cov --cov-report=html  # cobertura: abra htmlcov/index.html
```

`pytest` sem caminho já procura só em `tests/` (`testpaths` no `pyproject.toml`), então não coleta mais
`docs/python-standards/tests` por engano.

## Marcas (markers)

Registradas no `pyproject.toml`. Com `--strict-markers`, uma marca com erro de digitação falha em vez de ser
ignorada.

- **`live`**: chama API paga. É **pulado** a não ser que a expressão `-m` cite `live` (regra em
  [conftest.py](conftest.py)). Assim, `-m "not slow"` não liga os testes pagos sem querer.
- **`slow`**: demora vários segundos. Hoje: o smoke de todas as rotas do tracing, a concorrência entre dois
  processos no storage e os dois testes de cancelamento.

## Onde pôr um teste novo

1. **Que tipo é?** Testa uma função ou classe sozinha → `unit/`. Precisa do agente montado, de um servidor ou
   de vários módulos juntos → `integration/`. É uma regra sobre o código ou os arquivos → `architecture/`.
   Precisa do modelo de verdade → `live/`.
2. **Em que pasta?** A que corresponde ao módulo em `src/`. Se a pasta não existe, crie-a com um
   `__init__.py` vazio (sem ele, dois arquivos com o mesmo nome em pastas diferentes colidem).
3. **Nome:** `test_<assunto>.py`; funções `test_<o_que_deve_acontecer>`, escritas como frase
   (`test_unknown_model_or_missing_usage_has_no_cost`).
4. **Dublês:** use os de [support/](support/) antes de criar outro. Se um dublê servir para mais de um
   arquivo, ele vai para `support/`, não para dentro de um teste.
5. **Sem custo:** fora de `live/`, nenhum teste chama rede externa nem escreve em `local_database/`. Use
   `tmp_path` para disco.
6. **Atualize o README da pasta** se o teste cobrir algo que ele ainda não cita.

## Fixtures comuns

Em [conftest.py](conftest.py):

- `repo_root`: a raiz do repositório. Fora de fixtures, use `from tests.support.paths import REPO_ROOT`.
  Nunca use `Path(__file__).parents[n]`, que quebra quando o arquivo muda de pasta.

## Pendências conhecidas

- Dívida de camadas: `architecture/test_layers.py` lista uma a uma as importações proibidas que já existem
  (`KNOWN_VIOLATIONS`) e os pacotes fora das camadas (`KNOWN_LOOSE_PACKAGES`). O teste passa com elas, falha
  com uma nova e falha também quando uma some, pedindo para tirá-la da lista.
- `src/frontend/tracing/dev_seed.py` importa `tests.support.fakes` para gerar dados sintéticos: o código da
  aplicação depende da pasta de testes. Se mudar um dublê usado ali, rode também
  `uv run python -m pytest tests/integration/http/tracing tests/smoke`.
- `integration/tracing/test_tracing.py` e `test_backfill_costs.py` importam ajudantes de
  `integration/streaming/test_streaming_e2e.py`. O ideal é movê-los para `support/`.
