# C4 — Nível 3: Diagramas de Componentes (Component Diagrams)

Este documento detalha os componentes internos das duas partes mais críticas da arquitetura:
1. **Núcleo Backend e Workers (Arquitetura Hexagonal / Ports & Adapters)** — refletindo diretamente a `ADR-002`, `ADR-001` e `ADR-003`.
2. **Frontend Web SPA (React + TypeScript)** — refletindo a captura acústica de alta fidelidade (`RF02`), os dois canais de eventos (`ADR-001`) e a integração client-side com o AnkiConnect (`ADR-003`).

---

## 1. Backend Core & Workers (Arquitetura Hexagonal)

Os containers **Backend API**, **Async Pipeline Worker** e **Roleplay Agent Worker** compartilham o mesmo núcleo de domínio puro (`domain/`) e camada de aplicação (`application/`), variando apenas nos **Driving Adapters** de entrada e na injeção de dependências (`RNF04`, `ADR-002`).

### Rastreabilidade
* **RFC-001:** RF01, RF03–RF08, RF10–RF14, RNF01, RNF04, RNF05, RNF07
* **ADR-001:** Entrypoints FastAPI/SSE, ARQ Consumer e `livekit-agents`
* **ADR-002:** Isolamento de `domain/`, `domain/ports/` (`typing.Protocol`), `LanguageAnalyzerStrategy` e `adapters/`
* **ADR-003:** `LocalVolumeStorageAdapter` implementando `StorageProvider`

```mermaid
C4Component
    title Diagrama de Componentes — Backend Core e Workers (Arquitetura Hexagonal)

    Container(web_spa, "Frontend Web SPA", "React / TypeScript", "Cliente web desktop.")
    Container(livekit_sfu, "LiveKit Server (SFU)", "LiveKit", "Transporte WebRTC para Roleplay.")
    ContainerQueue(redis, "Redis", "ARQ Queue + Pub/Sub", "Fila de jobs e eventos SSE.")
    ContainerDb(postgres, "PostgreSQL + pgvector", "Database", "Dados relacionais e embeddings.")
    ContainerDb(media_volume, "Volume de Mídia", "Docker Volume", "Arquivos .wav e TTS.")
    System_Ext(llm_api, "Provedor de LLM & Embeddings", "API Externa", "Modelos de linguagem.")
    System_Ext(tts_api, "Provedor de TTS", "API Externa", "Síntese de voz.")

    Container_Boundary(backend_core, "Backend Python (API + ARQ Worker + Roleplay Worker)") {

        Boundary(driving, "Driving Adapters (Entrypoints)") {
            Component(fastapi_routers, "FastAPI Routers & SSE Streamer", "FastAPI / Pydantic DTOs", "Endpoints REST (sessões, upload HTTP 202, analytics, mídia autenticada), token LiveKit e streaming SSE.")
            Component(arq_consumer, "ARQ Worker Consumer", "ARQ / asyncio", "Consome jobs da fila Redis para pipeline de monólogos e pós-processamento profundo de turnos de roleplay.")
            Component(livekit_runner, "LiveKit Agent Runner", "livekit-agents / Silero VAD", "Captura frames WebRTC, detecta fim de fala (VAD/barge-in) e publica áudio TTS do NPC.")
        }

        Boundary(application, "Application Layer (application/)") {
            Component(session_uc, "Session & Monologue Use Cases", "Python Services", "Orquestra criação de sessão (RF01), upload (RF02), pipeline acústico/pedagógico e consultas longitudinais (RF13).")
            Component(pedagogical_graph, "Pedagogical Evaluation Graph", "LangGraph", "Grafo paralelo de avaliação: verifica conectores-alvo (RF06), reformulações (RF07) e classifica speech gaps (RF08).")
            Component(roleplay_graph, "Roleplay State Machine", "LangGraph", "Instancia NPC e checklist de metas (RF10), conduz turnos (RF11) e encerra com relatório consolidado (RF12).")
            Component(adaptive_service, "Adaptive Exercise Service", "Python Service", "Consulta embeddings de speech_gaps históricos no pgvector para sugerir prompts e cenários (RF14).")
            Component(observability, "Pipeline Observability", "Structured Logging", "Registra métricas de latência por etapa: stt_ms, prosody_ms, llm_ms e tts_ms (RNF05).")
        }

        Boundary(domain, "Pure Domain Layer (domain/ — Zero Framework Imports)") {
            Component(domain_model, "Entities & Value Objects", "Python dataclasses", "PracticeSession, SpeechTurn, SpeechGap, WordTimestamp, PauseEvent, PitchPoint e FluencyMetrics.")
            Component(fluency_engine, "Fluency & Prosody Calculator", "Pure Python", "Calcula WPM/CPM efetivo, pausas > 1,2s com mapa temporal (RF04) e métricas de contorno F0 (RF05).")
            Component(lang_strategies, "LanguageAnalyzerStrategy & Registry", "Strategy Pattern", "StrategyRegistry resolve JapaneseAnalyzerStrategy (moras/N2) e MandarinAnalyzerStrategy (Pinyin/tons F0) (RNF01).")
            Component(domain_ports, "Domain Ports (Interfaces)", "typing.Protocol", "Contratos: SpeechToTextProvider, ProsodyAnalyzerProvider, TextToSpeechProvider, StorageProvider e SessionRepository (RNF07).")
        }

        Boundary(driven, "Driven Adapters (adapters/)") {
            Component(whisper_adapter, "FasterWhisperAdapter", "faster-whisper", "Implementa SpeechToTextProvider com alinhamento temporal por palavra/caractere (RF03, RNF07).")
            Component(parselmouth_adapter, "ParselmouthPitchAdapter", "Parselmouth / Praat", "Implementa ProsodyAnalyzerProvider extraindo curva F0 para Mandarim (RF05, RNF07).")
            Component(tts_adapter, "TTSProviderAdapter", "HTTP / SDK", "Implementa TextToSpeechProvider para áudio de NPC e flashcards Anki.")
            Component(llm_adapter, "LLM & Embedding Gateway", "LangChain / SDK", "Abstrai chamadas de inferência de LLM e geração de embeddings vetoriais.")
            Component(storage_adapter, "LocalVolumeStorageAdapter", "Local FS / StorageProvider", "Persiste e recupera áudios por chave/URI no volume compartilhado (ADR-003).")
            Component(repo_adapter, "SqlAlchemySessionRepository", "SQLAlchemy / AsyncPG", "Implementa SessionRepository com mapeamento imperativo e consultas pgvector.")
            Component(redis_adapter, "RedisArqAdapter", "ARQ / redis-py", "Enfileira jobs assíncronos e publica/consome eventos de progresso no Redis Pub/Sub.")
        }
    }

    %% Driving -> Application
    Rel(web_spa, fastapi_routers, "HTTP REST / SSE", "JSON / Multipart")
    Rel(livekit_sfu, livekit_runner, "Frames de áudio e controle", "WebRTC / WebSocket")
    Rel(redis, arq_consumer, "Entrega jobs de processamento", "ARQ")

    Rel(fastapi_routers, session_uc, "Aciona casos de uso")
    Rel(fastapi_routers, adaptive_service, "Solicita exercícios adaptativos")
    Rel(fastapi_routers, redis_adapter, "Enfileira jobs e lê Pub/Sub SSE")
    Rel(fastapi_routers, storage_adapter, "Serve arquivos de áudio")

    Rel(arq_consumer, session_uc, "Executa pipeline assíncrono")
    Rel(arq_consumer, pedagogical_graph, "Executa avaliação pedagógica")
    Rel(livekit_runner, roleplay_graph, "Executa turno conversacional")
    Rel(livekit_runner, redis_adapter, "Enfileira telemetria pós-turno")

    %% Application -> Domain & Observability
    Rel(session_uc, fluency_engine, "Calcula telemetria acústica")
    Rel(session_uc, lang_strategies, "Resolve estratégia por idioma (ja/zh)")
    Rel(session_uc, domain_ports, "Invoca contratos de infraestrutura")
    Rel(session_uc, observability, "Registra tempos de etapa")
    Rel(pedagogical_graph, domain_model, "Produz correções e SpeechGaps")
    Rel(pedagogical_graph, llm_adapter, "Invoca LLM")
    Rel(pedagogical_graph, observability, "Registra llm_ms")
    Rel(roleplay_graph, domain_ports, "Invoca STT, TTS e repositório")
    Rel(roleplay_graph, llm_adapter, "Gera resposta NPC e valida metas")
    Rel(roleplay_graph, observability, "Registra stt_ms, llm_ms, tts_ms")
    Rel(adaptive_service, repo_adapter, "Busca vizinhos no pgvector")
    Rel(adaptive_service, llm_adapter, "Gera prompts adaptativos")

    %% Domain interno
    Rel(fluency_engine, domain_model, "Manipula entidades e VOs")
    Rel(lang_strategies, domain_model, "Analisa estruturas e contornos")

    %% Driven Adapters -> Ports & External Infra
    Rel(whisper_adapter, domain_ports, "Implementa SpeechToTextProvider")
    Rel(parselmouth_adapter, domain_ports, "Implementa ProsodyAnalyzerProvider")
    Rel(tts_adapter, domain_ports, "Implementa TextToSpeechProvider")
    Rel(storage_adapter, domain_ports, "Implementa StorageProvider")
    Rel(repo_adapter, domain_ports, "Implementa SessionRepository")

    Rel(tts_adapter, tts_api, "Sintetiza voz", "HTTPS")
    Rel(llm_adapter, llm_api, "Chama LLM e Embeddings", "HTTPS")
    Rel(storage_adapter, media_volume, "Lê/grava .wav e TTS", "Local I/O")
    Rel(repo_adapter, postgres, "Persiste entidades e vetores", "SQL / AsyncPG")
    Rel(redis_adapter, redis, "Queue / PubSub", "Redis Protocol")

    UpdateLayoutConfig($c4ShapeInRow="4", $c4BoundaryInRow="1")
```

---

## 2. Frontend Web SPA (React + TypeScript)

O frontend concentra responsabilidades arquiteturais relevantes: captura de áudio sem perdas para monólogos (`RF02`), consumo duplo de eventos em tempo real (SSE + LiveKit SDK conforme `ADR-001`), renderização de telemetria tonal/acústica (`RF04`–`RF05`) e comunicação direta com o Anki Desktop no host do usuário (`ADR-003`).

### Rastreabilidade
* **RFC-001:** RF01, RF02, RF05, RF07, RF08, RF09, RF10–RF14, RNF02
* **ADR-001:** Dois mecanismos de entrega de eventos no cliente (SSE e LiveKit WebRTC/WebSocket)
* **ADR-003:** Serviço `frontend/src/services/ankiConnect.ts`

```mermaid
C4Component
    title Diagrama de Componentes — Frontend Web SPA (React + TypeScript)

    Person(learner, "Estudante de Idiomas", "Interage no navegador desktop.")
    Container(backend_api, "Backend API", "FastAPI", "API REST, SSE e mídia.")
    Container(livekit_sfu, "LiveKit Server (SFU)", "LiveKit", "WebRTC / WebSocket de roleplay.")
    System_Ext(anki, "Anki Desktop (AnkiConnect)", "localhost:8765", "Plugin local de flashcards.")

    Container_Boundary(frontend, "Frontend Web SPA (React + TypeScript + Vite)") {
        Component(session_setup, "Session Setup View", "React Component", "Configura idioma (ja/zh), modo (monologue/roleplay), timer 4-3-2, conectores-alvo e prompt livre (RF01).")
        Component(audio_recorder, "Audio Capture & WAV Encoder", "MediaRecorder / Web Audio API", "Captura áudio do microfone em PCM 16 kHz mono WAV e exibe forma de onda/volume em tempo real (RF02).")
        Component(monologue_view, "Monologue Feedback & Pitch View", "React + Charting", "Exibe transcrição alinhada, mapa de pausas > 1,2s, gráfico da curva F0 (zh), correções e lista de SpeechGaps (RF03-RF08).")
        Component(roleplay_view, "Roleplay Studio View", "React Component", "Interface conversacional com indicador de turno, checklist de objetivos em tempo real e relatório final (RF10-RF12).")
        Component(analytics_view, "Longitudinal & Adaptive Dashboard", "React + Charting", "Gráficos de evolução (WPM, pausas, acerto de estruturas) e sugestões adaptativas de exercícios (RF13, RF14).")

        Component(api_sse_client, "API & SSE Client", "Fetch / EventSource", "Envia requisições REST, faz upload do WAV (HTTP 202) e acompanha etapas do job via SSE (RNF02).")
        Component(livekit_client, "LiveKit WebRTC Client", "livekit-client SDK", "Gerencia conexão WebRTC (Opus/UDP) e sinalização WebSocket para áudio bidirecional no roleplay (ADR-001).")
        Component(anki_service, "AnkiConnect Service", "src/services/ankiConnect.ts", "Checa disponibilidade (version) e envia addNote com frase, leitura/Pinyin e áudio TTS para localhost:8765 (ADR-003).")
    }

    Rel(learner, session_setup, "Configura prática")
    Rel(learner, audio_recorder, "Grava monólogo pelo microfone")
    Rel(learner, monologue_view, "Analisa feedback e seleciona lacunas")
    Rel(learner, roleplay_view, "Conversa com NPC e acompanha metas")
    Rel(learner, analytics_view, "Acompanha evolução e aceita sugestões")

    Rel(session_setup, api_sse_client, "Cria sessão e solicita token LiveKit")
    Rel(audio_recorder, api_sse_client, "Submete WAV 16 kHz mono")
    Rel(monologue_view, api_sse_client, "Consome progresso SSE e resultado")
    Rel(monologue_view, anki_service, "Dispara exportação de SpeechGap")
    Rel(roleplay_view, livekit_client, "Conecta à sala e recebe estado de metas")
    Rel(roleplay_view, api_sse_client, "Consulta relatório consolidado")
    Rel(analytics_view, api_sse_client, "Consulta métricas e prompts adaptativos")

    Rel(api_sse_client, backend_api, "REST / Multipart / SSE", "HTTPS")
    Rel(livekit_client, livekit_sfu, "Mídia em tempo real e sinalização", "WebRTC / WebSocket")
    Rel(anki_service, anki, "version / addNote (CORS habilitado)", "HTTP POST localhost:8765")

    UpdateLayoutConfig($c4ShapeInRow="3", $c4BoundaryInRow="1")
```
