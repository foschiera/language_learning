# C4 — Diagramas Dinâmicos (Fluxos Críticos de Execução)

Estes diagramas de sequência demonstram as interações em tempo de execução para os **dois caminhos de áudio** definidos na `ADR-001` e para a **exportação client-side ao AnkiConnect** definida na `ADR-003`.

---

## Fluxo 1: Monólogo Livre Assíncrono (REST + ARQ + SSE) e Exportação para Anki

Atende `RF01`–`RF09`, `RNF02`, `RNF05`, `ADR-001` e `ADR-003`. Garante fidelidade acústica (WAV PCM 16 kHz mono), resposta não bloqueante (`HTTP 202 Accepted`) e envio direto de cartões do navegador para o Anki Desktop.

```mermaid
sequenceDiagram
    autonumber
    actor User as Estudante
    participant SPA as Frontend SPA
    participant API as Backend API
    participant Vol as Volume Mídia
    participant Redis as Redis (ARQ/PubSub)
    participant Worker as Async Worker
    participant AI as LLM & TTS APIs
    participant DB as PostgreSQL + pgvector
    participant Anki as AnkiConnect (localhost:8765)

    User->>SPA: Configura sessão (ja/zh, conectores, prompt) e grava WAV 16 kHz
    SPA->>API: POST /sessions/{id}/monologues (multipart WAV)
    API->>Vol: StorageProvider.save_audio(.wav)
    API->>Redis: Enfileira job ARQ
    API-->>SPA: HTTP 202 Accepted (job_id)

    SPA->>API: Abre stream SSE (/jobs/{job_id}/events)
    Redis->>Worker: Entrega job ARQ
    Worker->>Vol: StorageProvider.get_audio_bytes()

    Note over Worker: STT (Faster-Whisper) + Fluência (WPM, pausas > 1,2s)<br/>+ Curva F0 (Parselmouth para zh)

    Worker->>Redis: Publica progresso (Pub/Sub)
    Redis-->>API: Evento de progresso
    API-->>SPA: SSE: etapa acústica concluída

    Worker->>AI: LangGraph (conectores, correções, speech gaps) + Embeddings
    AI-->>Worker: Feedback pedagógico + vetores
    Worker->>AI: TTS para frases corrigidas
    AI-->>Worker: Áudios TTS
    Worker->>Vol: Salva áudios TTS
    Worker->>DB: Persiste transcrição, métricas, F0, gaps e vetores pgvector

    Worker->>Redis: Publica conclusão (Pub/Sub)
    Redis-->>API: Evento concluído
    API-->>SPA: SSE: análise completa

    Note over User,Anki: Exportação Client-Side (ADR-003 — sem passar pelo Docker)
    User->>SPA: Seleciona SpeechGap e clica em Exportar para Anki
    SPA->>Anki: POST version (verifica se Anki Desktop está aberto)
    Anki-->>SPA: OK
    SPA->>Anki: POST addNote (gatilho, frase corrigida, leitura/Pinyin, áudio TTS)
    Anki-->>SPA: note_id criado
```

---

## Fluxo 2: Roleplay Conversacional em Baixa Latência (WebRTC / LiveKit + Pós-Processamento ARQ)

Atende `RF10`–`RF12`, `RNF03` ($\le 3,5\text{s}$), `RNF05` e `ADR-001`. Separa o loop conversacional em tempo real (WebRTC Opus/UDP + Silero VAD com *barge-in*) da telemetria acústica profunda executada em background pelo worker ARQ.

```mermaid
sequenceDiagram
    autonumber
    actor User as Estudante
    participant SPA as Frontend SPA
    participant API as Backend API
    participant LK as LiveKit Server (SFU)
    participant Agent as Roleplay Worker (livekit-agents)
    participant AI as LLM & TTS APIs
    participant Vol as Volume Mídia
    participant Redis as Redis (ARQ)
    participant Worker as Async Worker
    participant DB as PostgreSQL + pgvector

    User->>SPA: Inicia Roleplay com prompt de contexto (RF01/RF10)
    SPA->>API: POST /sessions (instancia cenário, metas e token LiveKit)
    API->>DB: Salva sessão e checklist inicial
    API-->>SPA: session_id + token LiveKit

    SPA->>LK: Conecta WebSocket (SDP) e abre trilha WebRTC (Opus/UDP)
    LK-->>SPA: Confirma conexão WebRTC
    Agent->>LK: Conecta agente à sala de roleplay

    loop Turnos Conversacionais (Orçamento <= 3,5s — RNF03)
        User->>SPA: Fala turno no microfone
        SPA->>LK: Stream áudio Opus (WebRTC)
        LK->>Agent: Entrega frames de áudio
        Note over Agent: Silero VAD detecta fim de fala / barge-in<br/>+ STT rápido
        Agent->>AI: LangGraph (atualiza metas e gera fala do NPC)
        AI-->>Agent: Texto resposta + status do checklist
        Agent->>AI: Solicita TTS em streaming
        AI-->>Agent: Chunks de áudio TTS
        Agent->>LK: Publica trilha de áudio do NPC + eventos de metas
        LK-->>SPA: Reproduz resposta do NPC e atualiza checklist

        Note over Agent,Worker: Pós-processamento assíncrono sem impactar latência
        Agent->>Vol: Grava áudio do turno (.wav)
        Agent->>Redis: Enfileira job pós-turno no ARQ
        Redis->>Worker: Consome job pós-turno
        Worker->>DB: Persiste pausas, curva F0 e speech gaps do turno
    end

    Note over Agent,DB: Encerramento condicional (metas cumpridas ou limite de turnos — RF12)
    Agent->>DB: Consolida relatório final da sessão
    Agent->>LK: Sinaliza encerramento do roleplay
    LK-->>SPA: Exibe relatório agregado de desempenho
```
