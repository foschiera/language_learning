# C4 — Diagramas Dinâmicos (Fluxos Críticos de Execução)

Estes diagramas complementam os níveis estáticos do C4 demonstrando a sequência de interações em tempo de execução para os **dois caminhos de áudio** definidos na `ADR-001` e para a **exportação client-side ao AnkiConnect** definida na `ADR-003`.

---

## Fluxo 1: Monólogo Livre Assíncrono (REST + ARQ + SSE) e Exportação para Anki

Atende `RF01`–`RF09`, `RNF02`, `RNF05`, `ADR-001` e `ADR-003`. Garante integridade acústica (WAV PCM 16 kHz mono), resposta imediata (`HTTP 202 Accepted`) sem bloqueio da API e envio direto de cartões do navegador para o Anki Desktop.

```mermaid
C4Dynamic
    title Fluxo Dinâmico 1 — Monólogo Assíncrono com Telemetria e Exportação AnkiConnect

    Person(learner, "Estudante", "Navegador desktop")
    Container(web_spa, "Frontend Web SPA", "React / Web Audio API", "Grava WAV 16 kHz e exibe progresso SSE")
    Container(backend_api, "Backend API", "FastAPI", "REST + SSE + Storage")
    ContainerDb(media_volume, "Volume de Mídia", "StorageProvider", "Armazena .wav e TTS")
    ContainerQueue(redis, "Redis", "ARQ + Pub/Sub", "Fila de jobs e progresso")
    Container(arq_worker, "Async Pipeline Worker", "ARQ + Whisper + Parselmouth + LangGraph", "Executa pipeline pesado")
    ContainerDb(postgres, "PostgreSQL + pgvector", "Database", "Persiste métricas e embeddings")
    System_Ext(llm_api, "Provedor de LLM & Embeddings", "API Externa", "Avaliação pedagógica e vetores")
    System_Ext(tts_api, "Provedor de TTS", "API Externa", "Áudio para flashcards")
    System_Ext(anki, "Anki Desktop (AnkiConnect)", "localhost:8765", "Plugin local no host")

    Rel(learner, web_spa, "Configura sessão (ja/zh, conectores, prompt) e grava monólogo WAV 16 kHz")
    Rel(web_spa, backend_api, "POST /sessions/{id}/monologues (multipart WAV)", "HTTPS")
    Rel(backend_api, media_volume, "Persiste .wav via StorageProvider.save_audio()")
    Rel(backend_api, redis, "Enfileira job ARQ e retorna HTTP 202 Accepted ao frontend")
    Rel(web_spa, backend_api, "Abre conexão SSE para acompanhar o job", "SSE")
    Rel(redis, arq_worker, "Consome job da fila ARQ")
    Rel(arq_worker, media_volume, "Lê bytes do .wav via StorageProvider.get_audio_bytes()")
    Rel(arq_worker, llm_api, "Após Faster-Whisper + Fluência + F0 (Parselmouth), executa LangGraph e gera embeddings", "HTTPS")
    Rel(arq_worker, tts_api, "Sintetiza áudio TTS para frases corrigidas dos speech gaps", "HTTPS")
    Rel(arq_worker, postgres, "Salva transcrição alinhada, métricas, F0, speech gaps e vetores pgvector")
    Rel(arq_worker, redis, "Publica eventos de progresso e conclusão no Redis Pub/Sub")
    Rel(backend_api, web_spa, "Entrega atualizações e resultado final via SSE", "SSE")
    Rel(learner, web_spa, "Seleciona speech gaps e clica em Exportar para Anki")
    Rel(web_spa, anki, "Verifica version e envia addNote com frase corrigida e áudio TTS", "HTTP POST localhost:8765")

    UpdateLayoutConfig($c4ShapeInRow="3", $c4BoundaryInRow="1")
```

---

## Fluxo 2: Roleplay Conversacional em Baixa Latência (WebRTC / LiveKit + Pós-Processamento ARQ)

Atende `RF10`–`RF12`, `RNF03` ($\le 3,5\text{s}$), `RNF05` e `ADR-001`. Separa o caminho interativo em tempo real (mídia Opus sobre UDP/SRTP com VAD e *barge-in*) da telemetria acústica profunda executada em background pelo worker ARQ.

```mermaid
C4Dynamic
    title Fluxo Dinâmico 2 — Roleplay Multi-Turno via LiveKit (<= 3,5s) e Telemetria Pós-Turno

    Person(learner, "Estudante", "Microfone desktop")
    Container(web_spa, "Frontend Web SPA", "React + LiveKit SDK", "Interface de roleplay")
    Container(backend_api, "Backend API", "FastAPI", "Cria cenário e emite token LiveKit")
    Container(livekit_sfu, "LiveKit Server (SFU)", "LiveKit", "Media server WebRTC / WebSocket")
    Container(roleplay_worker, "Roleplay Agent Worker", "livekit-agents + Silero VAD + LangGraph", "Loop rápido STT -> LangGraph -> TTS")
    System_Ext(llm_api, "Provedor de LLM", "API Externa", "NPC e validação de metas")
    System_Ext(tts_api, "Provedor de TTS", "API Externa", "Streaming de voz do NPC")
    ContainerDb(media_volume, "Volume de Mídia", "StorageProvider", "Grava áudio dos turnos")
    ContainerQueue(redis, "Redis", "ARQ Queue", "Fila pós-turno")
    Container(arq_worker, "Async Pipeline Worker", "ARQ + Parselmouth", "Telemetria profunda assíncrona")
    ContainerDb(postgres, "PostgreSQL + pgvector", "Database", "Estado do roleplay e métricas")

    Rel(learner, web_spa, "Inicia sessão de Roleplay com prompt de contexto (RF01/RF10)")
    Rel(web_spa, backend_api, "POST /sessions (cria checklist de metas e retorna token LiveKit)", "HTTPS")
    Rel(web_spa, livekit_sfu, "Conecta via WebSocket (sinalização SDP) e envia áudio Opus em tempo real", "WebRTC / WebSocket")
    Rel(livekit_sfu, roleplay_worker, "Encaminha frames de áudio do usuário; Silero VAD detecta fim de fala / barge-in", "WebRTC")
    Rel(roleplay_worker, llm_api, "Após STT rápido, executa nó LangGraph para atualizar metas e gerar fala do NPC", "HTTPS")
    Rel(roleplay_worker, tts_api, "Sintetiza resposta do NPC em streaming (orçamento total <= 3,5s)", "HTTPS Stream")
    Rel(roleplay_worker, livekit_sfu, "Publica trilha de áudio TTS do NPC e eventos de checklist", "WebRTC / DataChannel")
    Rel(livekit_sfu, web_spa, "Reproduz voz do NPC e atualiza progresso de objetivos na tela", "WebRTC / WebSocket")
    Rel(roleplay_worker, media_volume, "Salva gravação do turno do usuário no StorageProvider")
    Rel(roleplay_worker, redis, "Enfileira job pós-turno no ARQ para análise profunda (pausas, F0, speech gaps)")
    Rel(redis, arq_worker, "Worker ARQ processa telemetria profunda sem impactar latência da conversa")
    Rel(arq_worker, postgres, "Persiste métricas do turno e relatório consolidado ao encerrar roleplay (RF12)")

    UpdateLayoutConfig($c4ShapeInRow="3", $c4BoundaryInRow="1")
```
