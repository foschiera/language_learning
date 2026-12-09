# C4 — Nível 4: Diagrama de Código (Domínio, Ports & Strategies)

Este diagrama detalha as fronteiras de código definidas na **ADR-002** e **ADR-003**, ilustrando como a camada `domain/` permanece 100% isolada de frameworks (`RNF04`), extensível para novos idiomas via *Strategy Pattern* (`RNF01`) e preparada para *fine-tuning* ou migração de storage via `typing.Protocol` (`RNF07`).

## Rastreabilidade
* **RFC-001:** RF03–RF08, RNF01, RNF04, RNF07
* **ADR-002:** `domain/` (`dataclasses`), `domain/ports/` (`typing.Protocol`), `domain/strategies/`, `adapters/`
* **ADR-003:** Contrato `StorageProvider` (`LocalVolumeStorageAdapter` -> futuro `S3StorageAdapter`)

---

## 1. Modelo de Domínio Puro e Extensibilidade de Idiomas (`domain/`)

```mermaid
classDiagram
    class PracticeSession {
        <<entity>>
        +UUID id
        +str language_code
        +str mode
        +int target_duration_sec
        +list~str~ target_structures
        +str context_prompt
        +list~SpeechTurn~ turns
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
        +list~WordTimestamp~ words
        +FluencyMetrics fluency
        +list~PitchPoint~ pitch_contour
        +list~SpeechGap~ gaps
    }

    class SpeechGap {
        <<entity>>
        +UUID id
        +UUID turn_id
        +str category
        +str context_trigger
        +str original_excerpt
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

    class FluencyMetrics {
        <<valueObject>>
        +float effective_wpm
        +float speaking_time_sec
        +float total_silence_sec
        +int long_pause_count
        +float max_pause_sec
        +list~PauseEvent~ pauses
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

    class StrategyRegistry {
        <<service>>
        -dict~str,LanguageAnalyzerStrategy~ _strategies
        +register(strategy: LanguageAnalyzerStrategy) None
        +resolve(language_code: str) LanguageAnalyzerStrategy
    }

    PracticeSession "1" *-- "0..*" SpeechTurn : contém
    SpeechTurn "1" *-- "0..*" WordTimestamp : alinhamento
    SpeechTurn "1" *-- "0..1" FluencyMetrics : telemetria
    SpeechTurn "1" *-- "0..*" PitchPoint : curva F0
    SpeechTurn "1" *-- "0..*" SpeechGap : lacunas
    FluencyMetrics "1" *-- "0..*" PauseEvent : pausas acima de 1,2s

    StrategyRegistry o-- LanguageAnalyzerStrategy : resolve por ISO
    LanguageAnalyzerStrategy <|.. JapaneseAnalyzerStrategy : implementa
    LanguageAnalyzerStrategy <|.. MandarinAnalyzerStrategy : implementa
    LanguageAnalyzerStrategy ..> PitchPoint : analisa
    LanguageAnalyzerStrategy ..> WordTimestamp : analisa
```

---

## 2. Ports (`domain/ports/`) e Driven Adapters (`adapters/`)

```mermaid
classDiagram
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
        +transcribe(audio_bytes: bytes, language: str) list~WordTimestamp~
    }

    class FineTunedSTTAdapter {
        <<adapter>>
        +transcribe(audio_bytes: bytes, language: str) list~WordTimestamp~
    }

    class ParselmouthPitchAdapter {
        <<adapter>>
        +extract_f0(audio_bytes: bytes, sample_rate: int) list~PitchPoint~
    }

    class LocalVolumeStorageAdapter {
        <<adapter>>
        +save_audio(key: str, data: bytes, content_type: str) str
        +get_audio_bytes(key: str) bytes
        +get_public_url(key: str) str
    }

    class S3StorageAdapter {
        <<adapter>>
        +save_audio(key: str, data: bytes, content_type: str) str
        +get_audio_bytes(key: str) bytes
        +get_public_url(key: str) str
    }

    class SqlAlchemySessionRepository {
        <<adapter>>
        +save_session(session: PracticeSession) None
        +get_session(session_id: UUID) PracticeSession
        +list_metrics_by_language(language: str) list~FluencyMetrics~
        +search_similar_gaps(embedding: list~float~, limit: int) list~SpeechGap~
    }

    class ExternalTTSAdapter {
        <<adapter>>
        +synthesize(text: str, language: str) bytes
    }

    SpeechToTextProvider <|.. FasterWhisperAdapter : MVP
    SpeechToTextProvider <|.. FineTunedSTTAdapter : Fine-Tuning Ready
    ProsodyAnalyzerProvider <|.. ParselmouthPitchAdapter : MVP
    TextToSpeechProvider <|.. ExternalTTSAdapter : MVP
    StorageProvider <|.. LocalVolumeStorageAdapter : Volume Docker
    StorageProvider <|.. S3StorageAdapter : Cloud / MinIO
    SessionRepository <|.. SqlAlchemySessionRepository : PostgreSQL + pgvector
```

## Restrições de Arquitetura (Verificadas em CI)
* **Pureza do Domínio (`RNF04`):** Nenhum módulo em `domain/` pode importar `fastapi`, `sqlalchemy`, `pydantic`, `langgraph`, `faster_whisper` ou `parselmouth`.
* **Qualidade Estática (DoD #4):** Tipagem verificada com `mypy --strict`, lint via `ruff`, testes unitários em `tests/unit/` com *Fake Adapters* em memória e testes de integração com PostgreSQL + `pgvector` via *Testcontainers*.
