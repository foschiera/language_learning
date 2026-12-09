# C4 — Nível 3: Diagramas de Componentes (Component Diagrams)

Este documento detalha os componentes internos das duas partes centrais da arquitetura:
1. **Núcleo Backend e Workers (Arquitetura Hexagonal)** — refletindo `ADR-002`, `ADR-001` e `ADR-003`.
2. **Frontend Web SPA (React + TypeScript)** — refletindo captura acústica (`RF02`), duplo canal de eventos (`ADR-001`) e integração client-side com AnkiConnect (`ADR-003`).

---

## 1. Backend Core & Workers (Arquitetura Hexagonal)

Os containers **Backend API**, **Async Pipeline Worker** e **Roleplay Agent Worker** compartilham o mesmo núcleo `domain/` (100% puro, sem frameworks — `RNF04`) e camada `application/`, variando nos *Driving Adapters* de entrada e na injeção dos *Driven Adapters* (`ADR-002`).

### Rastreabilidade
* **RFC-001:** RF01, RF03–RF08, RF10–RF14, RNF01, RNF04, RNF05, RNF07
* **ADR-001:** Entrypoints FastAPI/SSE, ARQ Consumer e `livekit-agents`
* **ADR-002:** Isolamento de `domain/`, `domain/ports/` (`typing.Protocol`), `LanguageAnalyzerStrategy` e `adapters/`
* **ADR-003:** `LocalVolumeStorageAdapter` implementando `StorageProvider`

```mermaid
flowchart TB
    subgraph entry_ext ["Origens de Entrada"]
        direction LR
        web_spa["Frontend Web SPA<br/>[REST / SSE]"]
        redis_in(["Redis Queue<br/>[ARQ Jobs]"])
        livekit_in["LiveKit Server<br/>[WebRTC / WS]"]
    end

    subgraph driving ["1. Driving Adapters (Entrypoints)"]
        direction LR
        fastapi_routers["FastAPI Routers & SSE<br/>[FastAPI / Pydantic]<br/>REST, HTTP 202, SSE e Mídia"]
        arq_consumer["ARQ Worker Consumer<br/>[ARQ / asyncio]<br/>Jobs de monólogo e pós-turno"]
        livekit_runner["LiveKit Agent Runner<br/>[livekit-agents / Silero VAD]<br/>VAD, barge-in e áudio RT"]
    end

    subgraph application ["2. Application Layer (application/) — Logs: stt_ms, prosody_ms, llm_ms, tts_ms (RNF05)"]
        direction LR
        session_uc["Session & Monologue Use Cases<br/>[Python Services]<br/>Sessões, uploads, métricas (RF13)"]
        pedagogical_graph["Pedagogical Graph<br/>[LangGraph]<br/>Conectores, correções e gaps (RF06-08)"]
        roleplay_graph["Roleplay State Machine<br/>[LangGraph]<br/>NPC, checklist e relatório (RF10-12)"]
        adaptive_uc["Adaptive Exercise Service<br/>[Python Service]<br/>Sugestões via pgvector (RF14)"]
    end

    subgraph domain ["3. Pure Domain Layer (domain/) — Zero Imports de Frameworks (RNF04)"]
        direction LR
        domain_model["Entities & Value Objects<br/>[dataclasses]<br/>Session, Turn, Gap, Metrics, F0"]
        fluency_engine["Fluency & Prosody Engine<br/>[Pure Python]<br/>WPM efetivo, pausas acima de 1,2s (RF04-05)"]
        lang_strategies["LanguageAnalyzerStrategy<br/>[StrategyRegistry]<br/>Japanese (ja) / Mandarin (zh) (RNF01)"]
        domain_ports["Domain Ports<br/>[typing.Protocol]<br/>STT, Prosody, TTS, Storage, Repo (RNF07)"]
    end

    subgraph driven ["4. Driven Adapters (adapters/)"]
        direction LR
        whisper_adapter["FasterWhisperAdapter<br/>[faster-whisper]<br/>STT alinhado (RF03)"]
        parselmouth_adapter["ParselmouthPitchAdapter<br/>[Praat / Parselmouth]<br/>Curva F0 (RF05)"]
        ai_gateways["LLM & TTS Gateways<br/>[SDK / HTTP]<br/>LLM, Embeddings e TTS"]
        storage_adapter["LocalVolumeStorageAdapter<br/>[StorageProvider]<br/>Volume Docker (ADR-003)"]
        repo_adapter["SqlAlchemySessionRepository<br/>[SQLAlchemy / AsyncPG]<br/>PostgreSQL + pgvector"]
        redis_adapter["RedisArqAdapter<br/>[ARQ / redis-py]<br/>Fila e Pub/Sub SSE"]
    end

    subgraph infra_out ["Infraestrutura e APIs Externas"]
        direction LR
        ext_ai["LLM / Embeddings / TTS<br/>[APIs Externas]"]
        media_vol[("Volume de Mídia<br/>[Docker Volume]")]
        postgres[("PostgreSQL + pgvector<br/>[Database]")]
        redis_out(["Redis<br/>[Queue / PubSub]"])
    end

    %% Origens -> Driving
    web_spa -->|"REST / SSE"| fastapi_routers
    redis_in -->|"Jobs"| arq_consumer
    livekit_in <-->|"Frames Opus"| livekit_runner

    %% Driving -> Application
    fastapi_routers --> session_uc
    fastapi_routers --> adaptive_uc
    arq_consumer --> session_uc
    arq_consumer --> pedagogical_graph
    livekit_runner --> roleplay_graph

    %% Application -> Domain
    session_uc --> fluency_engine
    session_uc --> lang_strategies
    session_uc --> domain_ports
    pedagogical_graph --> domain_model
    pedagogical_graph --> domain_ports
    roleplay_graph --> domain_ports
    adaptive_uc --> domain_ports

    %% Interno no Domain
    fluency_engine --> domain_model
    lang_strategies --> domain_model

    %% Driven Adapters implementam Ports (Inversão de Dependência)
    whisper_adapter -.->|"implementa"| domain_ports
    parselmouth_adapter -.->|"implementa"| domain_ports
    ai_gateways -.->|"implementa"| domain_ports
    storage_adapter -.->|"implementa"| domain_ports
    repo_adapter -.->|"implementa"| domain_ports
    redis_adapter -.->|"implementa"| domain_ports

    %% Driven -> Infra
    ai_gateways -->|"HTTPS"| ext_ai
    storage_adapter -->|"I/O"| media_vol
    repo_adapter -->|"SQL / Vector"| postgres
    redis_adapter -->|"PubSub / Queue"| redis_out

    classDef drivingCls fill:#2563EB,stroke:#1D4ED8,color:#FFFFFF,stroke-width:2px
    classDef appCls fill:#0284C7,stroke:#0369A1,color:#FFFFFF,stroke-width:2px
    classDef domainCls fill:#7C3AED,stroke:#5B21B6,color:#FFFFFF,stroke-width:2px
    classDef adapterCls fill:#0F766E,stroke:#115E59,color:#FFFFFF,stroke-width:2px
    classDef infraCls fill:#475569,stroke:#334155,color:#FFFFFF,stroke-width:2px

    class fastapi_routers,arq_consumer,livekit_runner drivingCls
    class session_uc,pedagogical_graph,roleplay_graph,adaptive_uc appCls
    class domain_model,fluency_engine,lang_strategies,domain_ports domainCls
    class whisper_adapter,parselmouth_adapter,ai_gateways,storage_adapter,repo_adapter,redis_adapter adapterCls
    class web_spa,redis_in,livekit_in,ext_ai,media_vol,postgres,redis_out infraCls

    style entry_ext fill:transparent,stroke:#64748B,stroke-dasharray: 4 3
    style driving fill:transparent,stroke:#3B82F6,stroke-width:1.5px,stroke-dasharray: 4 3
    style application fill:transparent,stroke:#0EA5E9,stroke-width:1.5px,stroke-dasharray: 4 3
    style domain fill:transparent,stroke:#8B5CF6,stroke-width:2px
    style driven fill:transparent,stroke:#14B8A6,stroke-width:1.5px,stroke-dasharray: 4 3
    style infra_out fill:transparent,stroke:#64748B,stroke-dasharray: 4 3
```

> **Nota sobre Observabilidade (`RNF05`):** Todos os casos de uso e nós LangGraph na camada `application/` são instrumentados com logs estruturados registrando `stt_ms`, `prosody_ms`, `llm_ms` e `tts_ms`.

---

## 2. Frontend Web SPA (React + TypeScript)

O frontend concentra a captura de áudio sem perdas (`RF02`), o consumo dos dois canais de eventos (`SSE` + `LiveKit SDK`, conforme `ADR-001`), a visualização de telemetria acústica/tonal (`RF04`–`RF05`) e a comunicação direta com o Anki Desktop no host (`ADR-003`).

### Rastreabilidade
* **RFC-001:** RF01, RF02, RF05, RF07, RF08, RF09, RF10–RF14, RNF02
* **ADR-001:** SSE para jobs assíncronos e LiveKit SDK para roleplay
* **ADR-003:** Serviço `frontend/src/services/ankiConnect.ts`

```mermaid
flowchart TB
    learner["Estudante de Idiomas<br/>[Pessoa]<br/>Navegador desktop + microfone"]

    subgraph spa ["Frontend Web SPA (React + TypeScript + Vite)"]
        direction TB

        subgraph views ["Camada de Interface (Views)"]
            direction LR
            session_setup["Session Setup View<br/>[React]<br/>Idioma (ja/zh), 4-3-2,<br/>conectores e prompt (RF01)"]
            audio_recorder["Audio Capture & WAV<br/>[Web Audio / MediaRecorder]<br/>PCM 16 kHz mono +<br/>onda em tempo real (RF02)"]
            monologue_view["Monologue & Pitch View<br/>[React + Charting]<br/>Pausas acima de 1,2s, curva F0 (zh),<br/>correções e gaps (RF03-08)"]
            roleplay_view["Roleplay Studio View<br/>[React]<br/>Turnos, checklist de metas<br/>e relatório final (RF10-12)"]
            analytics_view["Analytics Dashboard<br/>[React + Charting]<br/>Evolução longitudinal e<br/>prompts adaptativos (RF13-14)"]
        end

        subgraph services ["Camada de Serviços de Transporte"]
            direction LR
            api_sse_client["API & SSE Client<br/>[Fetch / EventSource]<br/>REST, HTTP 202 e<br/>progresso SSE (RNF02)"]
            livekit_client["LiveKit WebRTC Client<br/>[livekit-client SDK]<br/>Áudio Opus/UDP e<br/>WebSocket (ADR-001)"]
            anki_service["AnkiConnect Service<br/>[services/ankiConnect.ts]<br/>version check + addNote<br/>com áudio TTS (ADR-003)"]
        end
    end

    subgraph targets ["Destinos de Rede"]
        direction LR
        backend_api["Backend API<br/>[FastAPI]"]
        livekit_sfu["LiveKit Server (SFU)<br/>[WebRTC / WS]"]
        anki["Anki Desktop (AnkiConnect)<br/>[http://localhost:8765]"]
    end

    learner --> session_setup
    learner --> audio_recorder
    learner --> monologue_view
    learner --> roleplay_view
    learner --> analytics_view

    session_setup --> api_sse_client
    audio_recorder -->|"WAV 16 kHz"| api_sse_client
    monologue_view -->|"SSE / Resultado"| api_sse_client
    monologue_view -->|"Exportar gap"| anki_service
    roleplay_view -->|"Áudio RT / Metas"| livekit_client
    roleplay_view -->|"Relatório"| api_sse_client
    analytics_view --> api_sse_client

    api_sse_client -->|"REST / SSE"| backend_api
    livekit_client <-->|"WebRTC / WS"| livekit_sfu
    anki_service -->|"HTTP POST (CORS)"| anki

    classDef person fill:#08427B,stroke:#052E56,color:#FFFFFF,stroke-width:2px
    classDef viewCls fill:#2563EB,stroke:#1D4ED8,color:#FFFFFF,stroke-width:2px
    classDef svcCls fill:#0F766E,stroke:#115E59,color:#FFFFFF,stroke-width:2px
    classDef targetCls fill:#475569,stroke:#334155,color:#FFFFFF,stroke-width:2px

    class learner person
    class session_setup,audio_recorder,monologue_view,roleplay_view,analytics_view viewCls
    class api_sse_client,livekit_client,anki_service svcCls
    class backend_api,livekit_sfu,anki targetCls

    style spa fill:transparent,stroke:#64748B,stroke-width:2px,stroke-dasharray: 6 4
    style views fill:transparent,stroke:#3B82F6,stroke-width:1.5px,stroke-dasharray: 4 3
    style services fill:transparent,stroke:#14B8A6,stroke-width:1.5px,stroke-dasharray: 4 3
    style targets fill:transparent,stroke:#94A3B8,stroke-width:1.5px,stroke-dasharray: 4 3
```
