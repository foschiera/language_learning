# C4 — Nível 1: Diagrama de Contexto (System Context)

Este diagrama apresenta a **Plataforma de Aprendizado de Idiomas (Produção Oral)** como uma caixa-preta no centro do ecossistema, destacando o usuário principal e os sistemas externos com os quais a plataforma interage.

## Rastreabilidade
* **RFC-001:** RF01–RF14, RNF06, Non-Goals (usuário único desktop-first)
* **ADR-001:** Transporte híbrido de áudio (monólogos e roleplay)
* **ADR-003:** Integração client-side direta entre navegador e AnkiConnect (`http://localhost:8765`)

```mermaid
C4Context
    title Diagrama de Contexto — Plataforma de Aprendizado de Idiomas (MVP)

    Person(learner, "Estudante de Idiomas", "Pratica produção oral em Japonês (ja) e Mandarim (zh) via navegador desktop com microfone dedicado.")

    System(platform, "Plataforma de Produção Oral", "Sistema web para prática de monólogos com telemetria acústica determinística (WPM, pausas, F0), roleplay multi-turno com NPC via LangGraph, histórico longitudinal e geração adaptativa de exercícios.")

    System_Ext(anki, "Anki Desktop (AnkiConnect)", "Aplicação desktop local do usuário com plugin AnkiConnect (http://localhost:8765) para criação de cartões de repetição espaçada.")
    System_Ext(llm_api, "Provedor de LLM & Embeddings", "API externa de modelos de linguagem para avaliação pedagógica (estruturas-alvo, correções, classificação de speech gaps), condução de NPC no roleplay e geração de embeddings.")
    System_Ext(tts_api, "Provedor de TTS", "Serviço de síntese de voz (Text-to-Speech) para gerar o áudio de resposta do NPC no roleplay e os clipes de áudio anexados aos cartões do Anki.")

    Rel(learner, platform, "Configura sessões, grava monólogos, conversa em roleplay e analisa métricas", "HTTPS / WebRTC / SSE / WebSocket")
    Rel(platform, anki, "Exporta speech gaps com áudio TTS via navegador do usuário (client-side)", "HTTP JSON (localhost:8765)")
    Rel(platform, llm_api, "Envia transcrições, telemetria e contexto para avaliação, roleplay e embeddings", "HTTPS / JSON")
    Rel(platform, tts_api, "Solicita síntese de voz para falas do NPC e frases corrigidas", "HTTPS / Audio Stream")

    UpdateLayoutConfig($c4ShapeInRow="3", $c4BoundaryInRow="1")
```

## Notas Arquiteturais
1. **Motores Acústicos Locais (Não Externos):** *Faster-Whisper* (STT) e *Parselmouth/Praat* (extração de $F_0$) executam dentro dos containers da própria plataforma (por isso não aparecem como `System_Ext`), isolados por interfaces de domínio (`RNF07`, `ADR-002`).
2. **Integração Local com Anki (`ADR-003`):** A comunicação com o AnkiConnect ocorre diretamente a partir do navegador do usuário (`client-side`), evitando acoplamento de rede entre containers Docker e o host.
3. **Autenticação (`Non-Goals`):** No MVP, o sistema opera para usuário único via token estático/variável de ambiente, sem provedor de identidade externo (OAuth/OIDC).
