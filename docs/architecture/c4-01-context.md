# C4 — Nível 1: Diagrama de Contexto (System Context)

Este diagrama apresenta a **Plataforma de Aprendizado de Idiomas (Produção Oral)** no centro do ecossistema, destacando o usuário principal e os sistemas externos com os quais a plataforma interage.

## Rastreabilidade
* **RFC-001:** RF01–RF14, RNF06, Non-Goals (usuário único desktop-first)
* **ADR-001:** Transporte híbrido de áudio (monólogos e roleplay)
* **ADR-003:** Integração client-side direta entre navegador e AnkiConnect (`http://localhost:8765`)

```mermaid
flowchart TB
    learner["Estudante de Idiomas<br/>[Pessoa]<br/>Pratica fala em Japonês (ja) e Mandarim (zh)<br/>via navegador desktop com microfone"]

    platform["Plataforma de Produção Oral<br/>[Sistema de Software]<br/>Monólogos com telemetria (WPM, pausas, F0),<br/>roleplay com NPC (LangGraph), histórico<br/>e exercícios adaptativos"]

    anki["Anki Desktop (AnkiConnect)<br/>[Sistema Externo Local]<br/>API local http://localhost:8765<br/>para flashcards de repetição espaçada"]

    llm_api["Provedor de LLM & Embeddings<br/>[Sistema Externo]<br/>Avaliação pedagógica, NPC do roleplay<br/>e embeddings de speech gaps"]

    tts_api["Provedor de TTS<br/>[Sistema Externo]<br/>Síntese de voz para respostas do NPC<br/>e áudios dos cartões Anki"]

    learner -->|"Pratica fala e analisa métricas<br/>(HTTPS / WebRTC / SSE)"| platform
    platform -->|"Exporta flashcards via navegador<br/>(HTTP JSON localhost:8765)"| anki
    platform -->|"Avaliação, roleplay e embeddings<br/>(HTTPS / JSON)"| llm_api
    platform -->|"Síntese de fala<br/>(HTTPS / Audio Stream)"| tts_api

    classDef person fill:#08427B,stroke:#052E56,color:#FFFFFF,stroke-width:2px
    classDef system fill:#1168BD,stroke:#0B4884,color:#FFFFFF,stroke-width:2px
    classDef external fill:#475569,stroke:#334155,color:#FFFFFF,stroke-width:2px

    class learner person
    class platform system
    class anki,llm_api,tts_api external
```

## Legenda e Notas Arquiteturais
* **Azul escuro:** Pessoa (`Person`) | **Azul médio:** Sistema em escopo (`System`) | **Cinza ardósia:** Sistema Externo (`System_Ext`).
1. **Motores Acústicos Locais:** *Faster-Whisper* (STT) e *Parselmouth/Praat* (extração de $F_0$) rodam nos containers da própria plataforma (isolados via `RNF07` / `ADR-002`).
2. **Integração Local com Anki (`ADR-003`):** A comunicação com o AnkiConnect ocorre diretamente pelo navegador do usuário (*client-side*), eliminando acoplamento entre containers Docker e o host.
3. **Autenticação (`Non-Goals`):** O MVP opera para usuário único via token estático/variável de ambiente, sem OAuth/OIDC externo.
