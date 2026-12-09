# C4 — Nível 2: Diagrama de Containers (Container Diagram)

Este diagrama detalha os containers executáveis e armazenamentos de dados que compõem a plataforma (orquestrados via `docker compose up` conforme `RNF06`), evidenciando a **arquitetura híbrida de dois caminhos de áudio** (`ADR-001`) e a **estratégia de armazenamento e integração local** (`ADR-003`).

## Rastreabilidade
* **RFC-001:** RF01–RF14, RNF02, RNF03, RNF05, RNF06
* **ADR-001:** Caminho 1 (REST + Redis/ARQ + SSE) e Caminho 2 (WebRTC via LiveKit SFU + `livekit-agents`)
* **ADR-003:** `ankiConnect.ts` no Frontend e Volume Compartilhado atrás de `StorageProvider`

```mermaid
C4Container
    title Diagrama de Containers — Plataforma de Produção Oral (MVP)

    Person(learner, "Estudante de Idiomas", "Acessa via navegador desktop com microfone.")

    System_Ext(anki, "Anki Desktop (AnkiConnect)", "API local http://localhost:8765 no dispositivo do usuário.")
    System_Ext(llm_api, "Provedor de LLM & Embeddings", "Inferência de linguagem para LangGraph e vetores de speech_gaps.")
    System_Ext(tts_api, "Provedor de TTS", "Síntese de fala para respostas do NPC e cartões Anki.")

    System_Boundary(platform, "Plataforma de Produção Oral (Docker Compose)") {
        Container(web_spa, "Frontend Web SPA", "React, TypeScript, Web Audio API, LiveKit SDK", "Interface desktop-first: grava WAV 16 kHz mono, streama WebRTC no roleplay, exibe progresso via SSE, plota curvas F0, painel longitudinal e exporta para Anki.")

        Container(backend_api, "Backend API", "Python, FastAPI", "Expõe API REST (sessões, upload de monólogos com HTTP 202, métricas, prompts adaptativos), stream SSE, emissão de tokens LiveKit e endpoint autenticado de mídia.")

        Container(arq_worker, "Async Pipeline Worker", "Python, ARQ, Faster-Whisper, Parselmouth, LangGraph", "Processa pipelines pesados sem bloquear a API: STT alinhado, telemetria de fluência, curva F0, avaliação pedagógica, classificação de speech gaps e geração de embeddings.")

        Container(livekit_sfu, "LiveKit Server (SFU)", "LiveKit (Self-hosted)", "Roteia mídia WebRTC em tempo real (Opus/UDP/SRTP) e sinalização WebSocket para sessões de roleplay com baixa latência.")

        Container(roleplay_worker, "Roleplay Agent Worker", "Python, livekit-agents, Silero VAD, LangGraph", "Consome áudio em tempo real, aplica VAD/barge-in, executa loop rápido STT -> LangGraph -> TTS (<= 3,5s) e envia turnos gravados para telemetria assíncrona.")

        ContainerQueue(redis, "Redis", "Redis (ARQ Queue + Pub/Sub)", "Fila de jobs assíncronos (ARQ) para monólogos/pós-turnos e barramento Pub/Sub para eventos de progresso SSE.")

        ContainerDb(postgres, "Banco de Dados", "PostgreSQL + pgvector", "Persiste sessões, turnos, timestamps, métricas de fluência, contornos F0, speech gaps e embeddings vetoriais para exercícios adaptativos.")

        ContainerDb(media_volume, "Volume de Mídia Compartilhado", "Docker Volume (StorageProvider)", "Armazena arquivos .wav gravados pelo usuário e áudios TTS gerados; montado nos containers API e Workers.")
    }

    %% Interações do Usuário e Frontend
    Rel(learner, web_spa, "Interage com interface, grava voz e conversa", "HTTPS / Navegador")
    Rel(web_spa, backend_api, "Envia configurações, faz upload de WAV 16 kHz, consulta métricas e consome SSE", "REST / JSON / Multipart / SSE")
    Rel(web_spa, livekit_sfu, "Transmite e recebe áudio em tempo real + sinalização no Roleplay", "WebRTC (Opus/UDP) & WebSocket")
    Rel(web_spa, anki, "Verifica versão e exporta flashcards (addNote) diretamente do navegador", "HTTP POST (localhost:8765)")

    %% Caminho 1: Monólogos & Pós-Processamento Assíncrono
    Rel(backend_api, media_volume, "Salva e serve arquivos de áudio via StorageProvider", "Local I/O")
    Rel(backend_api, redis, "Enfileira jobs ARQ e assina canais Pub/Sub para SSE", "Redis Protocol")
    Rel(backend_api, postgres, "Lê/escreve sessões, métricas longitudinais e consultas pgvector", "SQL / AsyncPG")
    Rel(arq_worker, redis, "Consome jobs ARQ e publica eventos de progresso no Pub/Sub", "Redis Protocol")
    Rel(arq_worker, media_volume, "Lê gravações .wav e salva áudios TTS via StorageProvider", "Local I/O")
    Rel(arq_worker, postgres, "Persiste transcrições, telemetria, speech gaps e embeddings", "SQL / AsyncPG")
    Rel(arq_worker, llm_api, "Executa avaliação pedagógica, classificação de gaps e embeddings", "HTTPS / JSON")
    Rel(arq_worker, tts_api, "Sintetiza áudio de frases corrigidas para cartões Anki", "HTTPS")

    %% Caminho 2: Roleplay Conversacional (Baixa Latência)
    Rel(livekit_sfu, roleplay_worker, "Entrega frames de áudio do usuário e recebe trilha TTS do NPC", "WebRTC / WebSocket")
    Rel(roleplay_worker, llm_api, "Executa transições do grafo LangGraph e respostas do NPC", "HTTPS / JSON")
    Rel(roleplay_worker, tts_api, "Sintetiza resposta falada do NPC em streaming", "HTTPS / Stream")
    Rel(roleplay_worker, media_volume, "Grava áudio do turno do usuário e áudio do NPC", "Local I/O")
    Rel(roleplay_worker, redis, "Enfileira job pós-turno no ARQ para telemetria profunda", "Redis Protocol")
    Rel(roleplay_worker, postgres, "Atualiza estado de turnos e checklist de metas do roleplay", "SQL / AsyncPG")

    UpdateLayoutConfig($c4ShapeInRow="3", $c4BoundaryInRow="1")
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
