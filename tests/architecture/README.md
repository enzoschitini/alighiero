# architecture: regras do repositório

**O que cobre:** regras que o projeto decidiu seguir e que nenhum teste de comportamento pegaria. Estes testes
leem o código e os arquivos; não executam a aplicação.

| Arquivo | Regra |
|---|---|
| `test_layers.py` | Direção das dependências em `src/`: cada camada só importa o que a tabela `ALLOWED` lista; o `frontend` só vê `agents` e `applications` pelos catálogos. O `harness` não cita nenhum agente específico. |
| `test_blog.py` | Todo artigo do blog existe nos três idiomas e o índice está em dia. |

**Dívida conhecida, listada item a item** no topo de `test_layers.py` (hoje vazias):
- `KNOWN_LOOSE_PACKAGES`: pacotes de `src/` fora de `LAYERS`;
- `KNOWN_VIOLATIONS`: importações proibidas que já existem, sem número de linha.

O teste passa com essa dívida e falha em dois casos:
- **apareceu uma violação nova**: a mensagem mostra o módulo e a linha. Corrija a importação; não a acrescente
  à lista sem uma decisão consciente;
- **uma violação da lista sumiu**: ótimo, alguém pagou a dívida. Tire o item da lista.

**Ideias de regras para acrescentar:**
- toda aplicação do catálogo está em `apps/registry.js`;
- todo modelo do catálogo tem preço em `harness/model/pricing.py`;
- os `prompts/rules/*.md` compartilhados entre `laura` e `laura-deep` não divergem sem querer.

**Como rodar:** `uv run python -m pytest tests/architecture`

**Custo:** nenhum.
