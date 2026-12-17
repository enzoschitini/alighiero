# integration/storage

**O que cobre:** o armazenamento local (`src/storage/`) escrevendo em disco de verdade, e quem o usa
(memória, anexos, migração).

| Arquivo | Cobre |
|---|---|
| `test_storage.py` | Coleções JSON (CRUD, ordem, ids, arquivo corrompido, locks), file store com chaves hostis, memória e sessões, concorrência entre dois processos. |

**Dublês:** `support/storage_worker.py` roda no processo filho do teste de concorrência.

**Lento (`slow`):** `test_two_processes_insert_without_losing_documents` (≈ 10 s).

**Como rodar:** `uv run python -m pytest tests/integration/storage`

**Custo:** nenhum.
