# MANDO-LLM environment

Use the [single-method checkout and setup](../../deep_learning/shared/mando_llm/README.md)
on Linux x86-64 or in WSL2. The launcher manages its own train environment,
C grammar and tokenizer. [CPU](../../deep_learning/shared/mando_llm/env/cpu.lock)
and [CUDA 12.8](../../deep_learning/shared/mando_llm/env/cu128.lock) have separate
wheel locks. The CUDA build uses the repository's pinned DGL core.
The optional V0 exporter for A and B2R uses the separate MVD-HG Python 3.8
environment. No traditional detector or MVD-HG training installation is required.

See the [handoff](../../deep_learning/shared/mando_llm/HANDOFF.md) for versions,
verification, profiles and hardware limitations.
