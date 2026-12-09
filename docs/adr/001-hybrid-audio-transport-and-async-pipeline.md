# ADR-001: Arquitetura Híbrida de Transporte de Áudio (WebRTC + REST/ARQ/SSE)

* **Status:** Aceito
* **Data:** 2026-12-09
* **Requisitos Relacionados:** RF02, RF03, RF04, RF05, RF11, RNF02, RNF03

## Contexto e Problema

A plataforma suporta dois modos de prática oral com restrições físicas e de rede opostas:
1. **Monólogos Livres (`RF02`–`RF05`):** Áudios extensos (1 a 4 minutos) que exigem integridade total do sinal (WAV PCM 16 kHz mono) para alinhamento temporal preciso, detecção de pausas longas ($> 1,2\text{s}$) e extração da curva de frequência fundamental ($F_0$) nos tons do mandarim. O processamento leva vários segundos e não pode bloquear o event loop da API (`RNF02`).
2. **Roleplay Conversacional (`RF10`–`RF12`):** Turnos curtos e interativos onde a latência ponta a ponta entre o fim da fala do usuário e o início da resposta do NPC precisa ser $\le 3,5\text{s}$ (`RNF03`), exigindo detecção rápida de fim de fala (VAD) e suporte a interrupção natural (*barge-in*).

## Alternativas Consideradas

* **Alternativa 1 — Pipeline Único REST + Fila Assíncrona:** Gravar o arquivo completo no navegador e enviar via HTTP POST para uma fila em ambos os modos. *Descartada para o Roleplay* por introduzir latência de serialização, upload de arquivo completo e enfileiramento que inviabiliza o orçamento de $\le 3,5\text{s}$ e impede *barge-in*.
* **Alternativa 2 — WebRTC Puro em Python (`aiortc`):** Implementar o servidor WebRTC diretamente no backend Python. *Descartada* pelo alto custo operacional de gerenciar negociação ICE/STUN/TURN, portas UDP dinâmicas no Docker Compose e codificação de mídia em Python puro.
* **Alternativa 3 — Arquitetura Híbrida (REST + ARQ + SSE para Monólogos; WebRTC via LiveKit + WebSocket de sinalização para Roleplay):** Separar o caminho de transporte de acordo com a natureza da carga de trabalho.

## Decisão

Adotar a **Alternativa 3 (Arquitetura Híbrida de Dois Caminhos)**:

1. **Caminho de Alta Fidelidade Acústica (Monólogos e Pós-Processamento):**
   * O frontend grava áudio sem perdas (WAV 16 kHz mono) via `MediaRecorder` / Web Audio API e envia via `POST /sessions/{id}/monologues` (REST).
   * A API FastAPI persiste o arquivo via `StorageProvider`, enfileira um job assíncrono no **Redis** usando **ARQ** (escolhido em vez do Celery por ser nativamente `asyncio`) e retorna `HTTP 202 Accepted`.
   * Um worker dedicado processa Faster-Whisper, Parselmouth ($F_0$) e o grafo paralelo do LangGraph, publicando o progresso no Redis Pub/Sub para entrega ao frontend via **Server-Sent Events (SSE)**.
2. **Caminho Conversacional de Baixa Latência (Roleplay):**
   * O tráfego de mídia em tempo real (codec Opus sobre UDP/SRTP) é gerenciado por um container self-hosted do **LiveKit Server (SFU)**, com sinalização SDP e eventos de controle trafegando via **WebSocket**.
   * Um worker de agente (`livekit-agents`) consome os frames de áudio, aplica Silero VAD, executa o loop rápido `STT -> LangGraph -> TTS` e publica a trilha de áudio de retorno. Ao final de cada turno, o áudio gravado também é encaminhado ao worker ARQ para telemetria profunda assíncrona.

## Consequências

* **Positivas:**
  * Atende rigorosamente tanto a fidelidade acústica dos monólogos quanto o orçamento de latência ($\le 3,5\text{s}$) do roleplay.
  * Permite implementar e validar o caminho REST + ARQ na Semana 1 e acoplar o container LiveKit na Semana 2 sem refatorar o core.
  * Evita debugging complexo de rede UDP/TURN no Docker ao delegar a camada SFU ao LiveKit.
* **Negativas / Trade-offs:**
  * Aumenta o número de serviços no `docker-compose.yml` (adiciona Redis e LiveKit Server).
  * Exige manter dois mecanismos de entrega de eventos no frontend (SSE para jobs de monólogo e WebSocket/LiveKit SDK para sessões de roleplay).
