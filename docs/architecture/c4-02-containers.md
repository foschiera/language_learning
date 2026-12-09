# C4 — Nível 2: Diagrama de Containers (Container Diagram)

Este diagrama detalha os containers executáveis e armazenamentos de dados orquestrados via `docker compose up` (`RNF06`), evidenciando os **dois caminhos de áudio** (`ADR-001`), o armazenamento compartilhado (`StorageProvider`) e a integração client-side com o **AnkiConnect** (`ADR-003`).

## Rastreabilidade
* **RFC-001:** RF01–RF14, RNF02, RNF03, RNF05, RNF06
* **ADR-001:** Caminho 1 (REST + Redis/ARQ + SSE) e Caminho 2 (WebRTC via LiveKit SFU + `livekit-agents`)
* **ADR-003:** `ankiConnect.ts` no Frontend e Volume Compartilhado atrás de `StorageProvider`

```mermaid
flowchart TB
    learner["Estudante de Idiomas<br/>[Pessoa]<br/>Navegador desktop + microfone"]

    anki["Anki Desktop (AnkiConnect)<br/>[Sistema Externo Local]<br/>http://localhost:8765"]

    subgraph platform ["Plataforma de Produção Oral (Docker Compose)"]
        direction TB

        web_spa["Frontend Web SPA<br/>[React, TypeScript, Web Audio, LiveKit SDK]<br/>Captura WAV 16 kHz, SSE, WebRTC,<br/>curvas F0, painel e exportação Anki"]

        subgraph path_monologue ["Caminho 1: Monólogos e Pós-Processamento Assíncrono (ADR-001)"]
            direction TB
            backend_api["Backend API<br/>[Python / FastAPI]<br/>REST, HTTP 202, SSE,<br/>tokens LiveKit e mídia"]
            redis(["Redis<br/>[ARQ Queue + Pub/Sub]<br/>Fila de jobs e eventos SSE"])
            arq_worker["Async Pipeline Worker<br/>[ARQ, Faster-Whisper, Parselmouth, LangGraph]<br/>STT alinhado, fluência, F0,<br/>avaliação e embeddings"]
        end

        subgraph path_roleplay ["Caminho 2: Roleplay Baixa Latência até 3,5s (ADR-001)"]
            direction TB
            livekit_sfu["LiveKit Server (SFU)<br/>[LiveKit Self-hosted]<br/>Mídia WebRTC Opus/UDP<br/>e sinalização WebSocket"]
            roleplay_worker["Roleplay Agent Worker<br/>[livekit-agents, Silero VAD, LangGraph]<br/>VAD/barge-in e loop rápido<br/>STT / LangGraph / TTS"]
        end

        subgraph storage_layer ["Persistência e Mídia Compartilhada"]
            direction LR
            postgres[("PostgreSQL + pgvector<br/>[Banco Relacional e Vetorial]<br/>Sessões, métricas, F0,<br/>speech gaps e embeddings")]
            media_volume[("Volume de Mídia<br/>[Docker Volume / StorageProvider]<br/>Gravações .wav e áudios TTS")]
        end
    end

    subgraph externals ["Serviços Externos de IA"]
        direction LR
        llm_api["Provedor de LLM & Embeddings<br/>[API Externa]<br/>LangGraph e vetores"]
        tts_api["Provedor de TTS<br/>[API Externa]<br/>Voz do NPC e flashcards"]
    end

    %% Topo: Usuário e Frontend
    learner -->|"HTTPS / Microfone"| web_spa
    web_spa -->|"addNote / version<br/>(HTTP localhost:8765)"| anki

    %% Frontend -> Caminhos
    web_spa -->|"REST / WAV 16 kHz / SSE"| backend_api
    web_spa <-->|"WebRTC (Opus) / WebSocket"| livekit_sfu

    %% Caminho 1 interno
    backend_api -->|"Enfileira job ARQ"| redis
    redis -->|"Pub/Sub progresso"| backend_api
    redis -->|"Entrega job"| arq_worker

    %% Caminho 2 interno e ponte para pós-processamento
    livekit_sfu <-->|"Áudio RT / Controle"| roleplay_worker
    roleplay_worker -.->|"Job pós-turno (ARQ)"| redis

    %% Acesso a dados e mídia
    backend_api -->|"SQL / pgvector"| postgres
    backend_api -->|"Salva / Serve .wav"| media_volume
    arq_worker -->|"Persiste análise"| postgres
    arq_worker -->|"Lê .wav / Salva TTS"| media_volume
    roleplay_worker -->|"Atualiza metas"| postgres
    roleplay_worker -->|"Grava turno .wav"| media_volume

    %% Serviços Externos
    arq_worker -->|"Avaliação / Embeddings"| llm_api
    arq_worker -->|"TTS flashcards"| tts_api
    roleplay_worker -->|"NPC / Metas"| llm_api
    roleplay_worker -->|"TTS streaming"| tts_api

    classDef person fill:#08427B,stroke:#052E56,color:#FFFFFF,stroke-width:2px
    classDef container fill:#2563EB,stroke:#1D4ED8,color:#FFFFFF,stroke-width:2px
    classDef database fill:#1E40AF,stroke:#1E3A8A,color:#FFFFFF,stroke-width:2px
    classDef queue fill:#0F766E,stroke:#115E59,color:#FFFFFF,stroke-width:2px
    classDef external fill:#475569,stroke:#334155,color:#FFFFFF,stroke-width:2px

    class learner person
    class web_spa,backend_api,arq_worker,livekit_sfu,roleplay_worker container
    class postgres,media_volume database
    class redis queue
    class anki,llm_api,tts_api external

    style platform fill:transparent,stroke:#64748B,stroke-width:2px,stroke-dasharray: 6 4
    style path_monologue fill:transparent,stroke:#3B82F6,stroke-width:1.5px,stroke-dasharray: 4 3
    style path_roleplay fill:transparent,stroke:#10B981,stroke-width:1.5px,stroke-dasharray: 4 3
    style storage_layer fill:transparent,stroke:#6366F1,stroke-width:1.5px,stroke-dasharray: 4 3
    style externals fill:transparent,stroke:#94A3B8,stroke-width:1.5px,stroke-dasharray: 4 3
```

## Resumo dos Containers e Responsabilidades

| Container | Stack Principal | Papel Arquitetural |
| :--- | :--- | :--- |
| **Frontend Web SPA** | React, TypeScript, Web Audio API, LiveKit SDK | Captura WAV 16 kHz mono (`RF02`), cliente SSE (`RNF02`), cliente WebRTC (`ADR-001`), visualização de $F_0$ (`RF05`), painel analítico (`RF13`) e exportação client-side AnkiConnect (`ADR-003`). |
| **Backend API** | Python, FastAPI | Borda HTTP/SSE: valida requisições, retorna `202 Accepted` para pipelines assíncronos (`RNF02`), serve mídia via `StorageProvider` (`ADR-003`) e atende consultas analíticas/vetoriais (`RF13`, `RF14`). |
| **Async Pipeline Worker** | Python, ARQ, Faster-Whisper, Parselmouth, LangGraph | Execução isolada de STT com timestamps (`RF03`), fluência determinística (`RF04`), extração de $F_0$ (`RF05`), avaliação pedagógica (`RF06`–`RF08`) e embeddings (`RF14`). |
| **LiveKit Server (SFU)** | LiveKit (container self-hosted) | Gerencia mídia UDP/SRTP e sinalização WebSocket no roleplay, eliminando complexidade de ICE/TURN no Python (`ADR-001`). |
| **Roleplay Agent Worker** | Python, `livekit-agents`, Silero VAD, LangGraph | Atende o orçamento de latência $\le 3,5\text{s}$ (`RNF03`) com VAD e *barge-in*, gerenciando NPC e checklist de metas (`RF10`–`RF12`). |
| **Redis** | Redis | Fila assíncrona `asyncio` (ARQ) e canal Pub/Sub para progresso em tempo real (`ADR-001`). |
| **PostgreSQL + `pgvector`** | PostgreSQL 16+ com extensão `pgvector` | Persistência relacional e busca semântica de `speech_gaps` históricos (`RF13`, `RF14`). |
| **Volume de Mídia** | Docker Volume compartilhado | Armazenamento local abstraído por `StorageProvider` (`LocalVolumeStorageAdapter`), pronto para migração S3/MinIO (`ADR-003`). |
