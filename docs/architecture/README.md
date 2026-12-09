# Arquitetura do Sistema — Diagramas C4 (Mermaid)

Esta pasta contém a documentação arquitetural no padrão **C4 Model** (escrita em **Mermaid**) derivada dos requisitos em [01-rfc-mvp.md](../01-rfc-mvp.md) e das decisões registradas nos ADRs em [adr/](../adr/).

## Índice de Diagramas

| Nível / Visão | Arquivo | Tipo Mermaid | Escopo Principal |
| :--- | :--- | :--- | :--- |
| **Nível 1 — Contexto** | [c4-01-context.md](./c4-01-context.md) | `flowchart TB` (estilo C4) | Visão sistêmica da plataforma, ator principal (Estudante) e sistemas externos (AnkiConnect, LLM/Embeddings, TTS). |
| **Nível 2 — Containers** | [c4-02-containers.md](./c4-02-containers.md) | `flowchart TB` (estilo C4) | Stack Docker Compose (`Frontend SPA`, `Backend API`, `Async Worker`, `LiveKit SFU`, `Roleplay Worker`, `Redis`, `PostgreSQL + pgvector`, `Volume de Mídia`). |
| **Nível 3 — Componentes** | [c4-03-components.md](./c4-03-components.md) | `flowchart TB` (estilo C4) | Decomposição interna do **Backend Core/Workers (Arquitetura Hexagonal)** e do **Frontend Web SPA**. |
| **Nível 4 — Código** | [c4-04-code.md](./c4-04-code.md) | `classDiagram` | Entidades e Value Objects de `domain/`, `LanguageAnalyzerStrategy` (`ja`/`zh`) e contratos `typing.Protocol` com adapters concretos. |
| **Visão Dinâmica** | [c4-dynamic-flows.md](./c4-dynamic-flows.md) | `sequenceDiagram` | Sequência de execução dos dois caminhos de áudio: Monólogo Assíncrono + AnkiConnect e Roleplay WebRTC em baixa latência. |

> **Convenção Visual:** Os Níveis 1–3 utilizam `flowchart` com paleta C4 de alto contraste (em vez da sintaxe experimental `C4*` do Mermaid) para garantir roteamento automático de setas sem sobreposição de blocos e legibilidade dos rótulos tanto em tema escuro quanto claro.

## Matriz de Rastreabilidade (RFC + ADRs -> C4)

| Origem | Decisão / Requisito | Onde está representado |
| :--- | :--- | :--- |
| **[01-rfc-mvp.md](../01-rfc-mvp.md)** | `RF01`–`RF08` (Captura WAV, STT alinhado, fluência determinística, $F_0$, avaliação pedagógica e *speech gaps*) | Nível 2, Nível 3, Nível 4, Fluxo Dinâmico 1 |
| **[01-rfc-mvp.md](../01-rfc-mvp.md)** | `RF09` (Exportação AnkiConnect) e `RF13`–`RF14` (Histórico longitudinal + `pgvector` adaptativo) | Nível 1, Nível 2, Nível 3, Fluxo Dinâmico 1 |
| **[01-rfc-mvp.md](../01-rfc-mvp.md)** | `RF10`–`RF12` e `RNF03` (Roleplay multi-turno com orçamento $\le 3,5\text{s}$) | Nível 2, Nível 3, Fluxo Dinâmico 2 |
| **[ADR-001](../adr/001-hybrid-audio-transport-and-async-pipeline.md)** | Transporte híbrido: REST/ARQ/SSE (monólogos) + WebRTC/LiveKit/`livekit-agents` (roleplay) | Nível 2, Nível 3, Fluxos Dinâmicos 1 e 2 |
| **[ADR-002](../adr/002-domain-isolation-and-extensibility-strategies.md)** | Arquitetura Hexagonal (`domain/` puro, `typing.Protocol`, `LanguageAnalyzerStrategy`, `RNF01`/`RNF04`/`RNF07`) | Nível 3 (Backend), Nível 4 (Código) |
| **[ADR-003](../adr/003-client-side-anki-integration-and-storage-abstraction.md)** | `ankiConnect.ts` client-side (`localhost:8765`) e `StorageProvider` (`LocalVolumeStorageAdapter`) | Nível 1, Nível 2, Nível 3, Nível 4, Fluxo Dinâmico 1 |
