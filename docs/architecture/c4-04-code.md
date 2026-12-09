# C4 — Nível 4: Diagrama de Código (Domínio, Strategies e Ports)

Estes diagramas detalham as fronteiras de código definidas na **ADR-002** e **ADR-003**, divididos em três visões enxutas para facilitar a leitura:
1. **Entidades e Value Objects (`domain/models`)** — 100% Python puro (`dataclasses`, `RNF04`).
2. **Estratégias por Idioma (`domain/strategies`)** — *Strategy Pattern* para `ja` e `zh` (`RNF01`).
3. **Ports (`domain/ports`) e Adapters (`adapters/`)** — contratos `typing.Protocol` preparados para *fine-tuning* (`RNF07`) e migração de storage (`ADR-003`).

---

## 1. Modelo de Domínio Puro (`domain/models`)

```mermaid
classDiagram
    direction TB

    class PracticeSession {
        <<entity>>
        +UUID id
        +str language_code
        +str mode
        +int target_duration_sec
        +list~str~ target_structures
        +str context_prompt
        +datetime created_at
    }

    class SpeechTurn {
        <<entity>>
        +UUID id
        +UUID session_id
        +int turn_index
        +str speaker
        +str audio_key
        +str transcript
    }

    class SpeechGap {
        <<entity>>
        +UUID id
        +UUID turn_id
        +str category
        +str context_trigger
        +str corrected_phrase
        +str reading_or_pinyin
        +str tts_audio_key
        +list~float~ embedding
    }

    class WordTimestamp {
        <<valueObject>>
        +str word
        +float start_sec
        +float end_sec
        +float confidence
    }

    class FluencyMetrics {
        <<valueObject>>
        +float effective_wpm
        +float speaking_time_sec
        +float total_silence_sec
        +int long_pause_count
        +float max_pause_sec
    }

    class PauseEvent {
        <<valueObject>>
        +float start_sec
        +float end_sec
        +float duration_sec
        +str preceding_word
        +str following_word
    }

    class PitchPoint {
        <<valueObject>>
        +float time_sec
        +float f0_hz
        +bool voiced
    }

    PracticeSession "1" *-- "0..*" SpeechTurn : turns
    SpeechTurn "1" *-- "0..*" WordTimestamp : words
    SpeechTurn "1" *-- "0..1" FluencyMetrics : fluency
    SpeechTurn "1" *-- "0..*" PitchPoint : pitch_contour
    SpeechTurn "1" *-- "0..*" SpeechGap : gaps
    FluencyMetrics "1" *-- "0..*" PauseEvent : pauses acima de 1,2s
```

---

## 2. Extensibilidade de Idiomas (`domain/strategies` — RNF01)

```mermaid
classDiagram
    direction TB

    class StrategyRegistry {
        <<service>>
        -dict~str,LanguageAnalyzerStrategy~ _strategies
        +register(strategy: LanguageAnalyzerStrategy) None
        +resolve(language_code: str) LanguageAnalyzerStrategy
    }

    class LanguageAnalyzerStrategy {
        <<protocol>>
        +str language_code
        +count_speech_units(transcript: str) int
        +evaluate_target_structures(transcript: str, targets: list~str~) list~str~
        +analyze_prosody(pitch: list~PitchPoint~, words: list~WordTimestamp~) dict~str,float~
    }

    class JapaneseAnalyzerStrategy {
        <<strategy>>
        +str language_code
        +count_speech_units(transcript: str) int
        +evaluate_target_structures(transcript: str, targets: list~str~) list~str~
        +analyze_prosody(pitch: list~PitchPoint~, words: list~WordTimestamp~) dict~str,float~
    }

    class MandarinAnalyzerStrategy {
        <<strategy>>
        +str language_code
        +count_speech_units(transcript: str) int
        +evaluate_target_structures(transcript: str, targets: list~str~) list~str~
        +analyze_prosody(pitch: list~PitchPoint~, words: list~WordTimestamp~) dict~str,float~
    }

    StrategyRegistry o-- LanguageAnalyzerStrategy : resolve por ISO (ja / zh)
    LanguageAnalyzerStrategy <|.. JapaneseAnalyzerStrategy : moras e conectores N2
    LanguageAnalyzerStrategy <|.. MandarinAnalyzerStrategy : Pinyin e tons F0
```

---

## 3. Ports (`domain/ports`) e Driven Adapters (`adapters/` — RNF07 e ADR-003)

```mermaid
classDiagram
    direction LR

    class SpeechToTextProvider {
        <<protocol>>
        +transcribe(audio_bytes: bytes, language: str) list~WordTimestamp~
    }

    class ProsodyAnalyzerProvider {
        <<protocol>>
        +extract_f0(audio_bytes: bytes, sample_rate: int) list~PitchPoint~
    }

    class TextToSpeechProvider {
        <<protocol>>
        +synthesize(text: str, language: str) bytes
    }

    class StorageProvider {
        <<protocol>>
        +save_audio(key: str, data: bytes, content_type: str) str
        +get_audio_bytes(key: str) bytes
        +get_public_url(key: str) str
    }

    class SessionRepository {
        <<protocol>>
        +save_session(session: PracticeSession) None
        +get_session(session_id: UUID) PracticeSession
        +list_metrics_by_language(language: str) list~FluencyMetrics~
        +search_similar_gaps(embedding: list~float~, limit: int) list~SpeechGap~
    }

    class FasterWhisperAdapter {
        <<adapter>>
    }

    class FineTunedSTTAdapter {
        <<adapter>>
    }

    class ParselmouthPitchAdapter {
        <<adapter>>
    }

    class ExternalTTSAdapter {
        <<adapter>>
    }

    class LocalVolumeStorageAdapter {
        <<adapter>>
    }

    class S3StorageAdapter {
        <<adapter>>
    }

    class SqlAlchemySessionRepository {
        <<adapter>>
    }

    SpeechToTextProvider <|.. FasterWhisperAdapter : MVP
    SpeechToTextProvider <|.. FineTunedSTTAdapter : Futuro (RNF07)
    ProsodyAnalyzerProvider <|.. ParselmouthPitchAdapter : MVP
    TextToSpeechProvider <|.. ExternalTTSAdapter : MVP
    StorageProvider <|.. LocalVolumeStorageAdapter : Volume Docker
    StorageProvider <|.. S3StorageAdapter : Futuro (S3/MinIO)
    SessionRepository <|.. SqlAlchemySessionRepository : PostgreSQL + pgvector
```

## Restrições de Arquitetura (Verificadas em CI)
* **Pureza do Domínio (`RNF04`):** Nenhum módulo em `domain/` pode importar `fastapi`, `sqlalchemy`, `pydantic`, `langgraph`, `faster_whisper` ou `parselmouth`.
* **Qualidade Estática (DoD #4):** Tipagem verificada com `mypy --strict`, lint via `ruff`, testes unitários em `tests/unit/` com *Fake Adapters* em memória e testes de integração com PostgreSQL + `pgvector` via *Testcontainers*.
