# ADR-002: Isolamento de Domínio (Ports & Adapters) e Extensibilidade por Estratégia

* **Status:** Aceito
* **Data:** 2026-12-09
* **Requisitos Relacionados:** RF04, RF05, RF06, RNF01, RNF04, RNF07

## Contexto e Problema

O sistema precisa evoluir em três eixos sem gerar acoplamento rígido ou exigir reescrita do núcleo de negócio:
1. **Suporte Multi-Idioma (`RNF01`):** Iniciar com Japonês (`ja`) e Mandarim (`zh`), permitindo adicionar outros idiomas (ex.: Francês, Coreano) sem alterar rotas HTTP, schema base do banco ou máquinas de estado do LangGraph.
2. **Evolução de Modelos de ML (`RNF07`):** Utilizar modelos pré-treinados no MVP (*Faster-Whisper* e *Parselmouth*), mas permitir a substituição futura por checkpoints próprios (*fine-tuned* para fala não-nativa ou avaliação tonal específica) apenas via configuração.
3. **Testabilidade e Manutenibilidade (`RNF04`):** Garantir que regras matemáticas de telemetria acústica (WPM efetivo, detecção de pausas $> 1,2\text{s}$, análise de contornos $F_0$) sejam testadas em milissegundos sem subir containers ou carregar pesos de redes neurais.

## Alternativas Consideradas

* **Alternativa 1 — Arquitetura em Camadas Tradicional Acoplada ao ORM/Framework:** Definir modelos SQLAlchemy herdando de `DeclarativeBase` usados diretamente nas rotas FastAPI e nós do LangGraph. *Descartada* por violar `RNF04`, dificultar testes unitários puros e acoplar a lógica pedagógica ao banco de dados.
* **Alternativa 2 — Arquitetura Hexagonal (*Ports & Adapters*) + *Strategy Pattern*:** Isolar o domínio em Python puro (inspirado em *Architecture Patterns with Python / Cosmic Python*), invertendo dependências por meio de `typing.Protocol`.

## Decisão

Adotar a **Alternativa 2 (Arquitetura Hexagonal com *Strategy Pattern*)**, impondo as seguintes fronteiras estruturais no backend:

1. **Camada `domain/` 100% Pura (`RNF04`):**
   * Entidades (`PracticeSession`, `SpeechTurn`, `SpeechGap`) e Value Objects imutáveis (`WordTimestamp`, `PauseEvent`, `PitchPoint`, `FluencyMetrics`) são definidos como `dataclasses` padrão do Python.
   * Zero imports de `fastapi`, `sqlalchemy`, `pydantic` (modelos HTTP), `langgraph`, `faster_whisper` ou `parselmouth` são permitidos dentro de `domain/`.
2. **Contratos Explícitos via `typing.Protocol` (`RNF07`):**
   * A pasta `domain/ports/` define interfaces estruturais para todos os serviços externos: `SpeechToTextProvider`, `ProsodyAnalyzerProvider`, `TextToSpeechProvider`, `StorageProvider` e `SessionRepository`.
   * Implementações concretas (`FasterWhisperAdapter`, `ParselmouthPitchAdapter`, `SqlAlchemySessionRepository`) residem em `adapters/` e são injetadas nos casos de uso em `application/`. Trocar um modelo pré-treinado por um *fine-tuned* resume-se a registrar um novo adapter na fábrica de dependências.
3. **Extensibilidade de Idiomas via `LanguageAnalyzerStrategy` (`RNF01`):**
   * Cada idioma implementa `LanguageAnalyzerStrategy` em `domain/strategies/` (ex.: `JapaneseAnalyzerStrategy` para contagem de caracteres/moras e detecção de conectores N2; `MandarinAnalyzerStrategy` para alinhamento Pinyin e avaliação de contornos tonais $F_0$).
   * Um registro (`StrategyRegistry`) resolve a estratégia em tempo de execução pelo código ISO (`ja`, `zh`).

## Consequências

* **Positivas:**
  * Testes unitários em `tests/unit/` executam regras de fluência e prosódia usando *Fake Adapters* em memória, sem dependência de GPU, disco ou PostgreSQL.
  * A fronteira entre `domain/` e `adapters/` cria contratos claros que facilitam o desenvolvimento assistido por IA sem degradação arquitetural.
  * Prepara o sistema diretamente para *fine-tuning* futuro (`RNF07`) e novos idiomas (`RNF01`).
* **Negativas / Trade-offs:**
  * Maior volume inicial de código boilerplate (mapeamento imperativo do SQLAlchemy ou conversão entre entidades de domínio e DTOs Pydantic na borda da API).
  * Exige disciplina (garantida via `mypy --strict` e regras de lint) para evitar vazamento de tipos de infraestrutura para o domínio.
