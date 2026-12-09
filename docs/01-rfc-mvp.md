# RFC-001: Plataforma de Aprendizado de Idiomas com Foco em Produção Oral (MVP)

* **Status:** Aprovado (Baseline de Pré-Desenvolvimento)
* **Data:** Dezembro de 2026
* **Escopo Inicial:** Japonês (`ja` — consolidação pós-JLPT N2) e Mandarim (`zh` — conversação e sobrevivência de viagem)
* **Objetivo Arquitetural:** Construir um sistema escalável, desacoplado e orientável por dados para prática de fala, extração de telemetria acústica/lexical e retroalimentação via repetição espaçada.

---

## 1. Contexto e Problema

Ferramentas tradicionais de estudo de idiomas priorizam entrada passiva (leitura/escuta) ou chats genéricos baseados em LLM que não mensuram a fluência real do falante (hesitações, ritmo de fala, precisão tonal) nem integram as travas detectadas na fala ao ciclo diário de revisão espaçada (Anki). 

Esta plataforma resolve esse gargalo combinando processamento determinístico de áudio (STT com alinhamento temporal e análise prosódica) com orquestração agêntica via máquina de estados (LangGraph) para dois modos complementares: **Monólogos Livres com Telemetria** e **Cenários Guiados (Roleplay)**.

---

## 2. Requisitos Funcionais (RF)

### Módulo 1: Captura e Telemetria Acústica (MVP Core)
* **RF01 — Configuração de Contexto de Prática:** O usuário deve poder iniciar uma sessão informando:
  * Idioma (`ja` ou `zh`).
  * Modo de prática (`monologue` ou `roleplay`).
  * Tempo-alvo opcional (ex.: 4, 3 ou 2 minutos para técnica *4-3-2*).
  * Lista opcional de estruturas gramaticais ou conectores-alvo (ex.: `〜一方で`, `〜にもかかわらず`).
  * **Prompt livre de contextualização** (ex.: resumo de capítulo literário, debate de tema específico ou situação de viagem) a ser injetado no estado inicial do agente.
* **RF02 — Captura e Envio de Áudio:** A interface web deve gravar áudio via navegador (`MediaRecorder` / Web Audio API) em formato padronizado (16 kHz mono), exibir feedback visual de captação em tempo real e submeter o arquivo ao backend.
* **RF03 — Transcrição com Alinhamento Temporal:** O pipeline deve transcrever o áudio gerando timestamps precisos de início e fim por palavra/caractere (`[{word, start, end, confidence}]`).
* **RF04 — Cálculo Determinístico de Fluência (Telemetria):** Sem depender de LLMs, o módulo de domínio acústico deve calcular a partir dos timestamps e do sinal:
  * Taxa de elocução efetiva (palavras ou caracteres por minuto descontando silêncios).
  * Contagem e duração máxima de pausas/hesitações (silêncios $> 1,2\text{s}$).
  * Mapa temporal vinculando cada pausa longa ao trecho exato da transcrição.
* **RF05 — Análise Acústica Tonal (Mandarim):** Para sessões em `zh`, o pipeline deve extrair a curva de frequência fundamental ($F_0$) da fala do usuário para permitir comparação visual e numérica com o contorno tonal esperado.

### Módulo 2: Avaliação Pedagógica e Retroalimentação (MVP Core)
* **RF06 — Verificação de Estruturas-Alvo:** O agente deve verificar se os conectores ou padrões gramaticais definidos no `RF01` foram empregados e avaliar sua adequação semântica e sintática.
* **RF07 — Correção Assíncrona e Reformulação Natural:** O sistema deve apontar desvios gramaticais ou construções pouco naturais e sugerir alternativas idiomáticas adequadas ao nível-alvo, sem interromper o fluxo de fala do usuário.
* **RF08 — Identificação e Classificação de Lacunas (*Speech Gaps*):** Cruzar telemetria acústica com análise lexical para classificar travas detectadas na sessão (`hesitation`, `tone_error`, `grammar`, `vocabulary`).
* **RF09 — Exportação Client-Side para AnkiConnect:** O usuário deve poder selecionar lacunas detectadas na sessão e exportá-las diretamente pelo navegador para a API local do AnkiConnect (`http://localhost:8765`), gerando cartões de produção ativa (gatilho contextual na frente; frase corrigida e áudio TTS no verso).

### Módulo 3: Conversação Guiada / Roleplay (Expansão)
* **RF10 — Instanciação de Cenário e Metas:** A partir do prompt de contextualização (`RF01`), o sistema deve instanciar um personagem (NPC) e um checklist verificável de objetivos conversacionais.
* **RF11 — Loop Conversacional Multi-turno:** A cada turno de áudio do usuário, o grafo deve transcrever a fala, atualizar o status dos objetivos atingidos, gerar a resposta contextual do NPC e sintetizar o áudio correspondente (TTS).
* **RF12 — Encerramento Condicional e Consolidação:** Ao cumprir todas as metas ou atingir o limite máximo de turnos, o agente deve encerrar o roleplay e gerar um relatório agregado de desempenho da sessão.

### Módulo 4: Escalabilidade de Domínio e Histórico
* **RF13 — Histórico Longitudinal de Métricas:** Painel analítico exibindo a evolução temporal por idioma (WPM efetivo médio, frequência de pausas longas e taxa de acerto de estruturas-alvo).
* **RF14 — Geração Adaptativa de Exercícios (`pgvector`):** Consultar embeddings de `speech_gaps` históricos para sugerir prompts de monólogo ou cenários de roleplay direcionados às dificuldades recorrentes do usuário.

---

## 3. Requisitos Não-Funcionais (RNF)

* **RNF01 — Desacoplamento de Idiomas (Extensibilidade):** A adição de novos idiomas (ex.: francês ou coreano) não deve exigir alterações nas rotas HTTP, no schema relacional base ou na topologia do LangGraph — apenas a implementação de uma nova estratégia concreta aderente à interface `LanguageAnalyzerStrategy`.
* **RNF02 — Processamento Assíncrono Não-Bloqueante:** Uploads de áudio e inferências pesadas (STT e extração de pitch) devem ser processados em workers dedicados via fila, respondendo imediatamente com HTTP `202 Accepted` e atualizando o cliente via SSE/WebSocket.
* **RNF03 — Orçamento de Latência (Roleplay):** No modo conversacional, a latência ponta a ponta entre o término do envio do áudio do usuário e o início da reprodução da resposta do NPC deve ser $\le 3,5\text{s}$.
* **RNF04 — Isolamento de Domínio (Clean Architecture):** As regras de cálculo de telemetria acústica e avaliação pedagógica devem residir em camadas de domínio puras, sem acoplamento direto com FastAPI, SQLAlchemy ou SDKs de provedores externos.
* **RNF05 — Observabilidade e Telemetria de Sistema:** Cada execução de pipeline e nó do LangGraph deve registrar duração por etapa (`stt_ms`, `prosody_ms`, `llm_ms`, `tts_ms`) em logs estruturados.
* **RNF06 — Reprodutibilidade de Infraestrutura:** Toda a stack (API, worker, fila, banco PostgreSQL + `pgvector` e frontend) deve ser inicializada com um único comando `docker compose up`.
* **RNF07 — Extensibilidade de Modelos Acústicos (Fine-Tuning Ready):** Os motores de transcrição e análise prosódica devem ser isolados atrás de interfaces de provedor (`SpeechToTextProvider` e `ProsodyAnalyzerProvider`), permitindo a substituição futura de modelos genéricos por checkpoints próprios (*fine-tuned* para fala não-nativa ou avaliação tonal específica) apenas via configuração, sem refatoração do pipeline de negócio.

---

## 4. Restrições e Fora de Escopo (Non-Goals do MVP)

Para garantir foco na arquitetura core e entrega funcional dentro do ciclo planejado, ficam explicitamente fora do escopo inicial:
* **Autenticação Multi-Tenant / OAuth:** O MVP operará com identificação de usuário único via variável de ambiente/token estático.
* **Aplicativos Mobile Nativos:** O cliente será exclusivamente uma aplicação web desktop-first (necessária para uso de microfone dedicado e comunicação local com AnkiConnect).
* **Treinamento / Fine-Tuning de Modelos no MVP:** Serão utilizados modelos pré-treinados consolidados (*Faster-Whisper*, *Parselmouth/Praat*), mantendo apenas as interfaces preparadas conforme `RNF07`.
* **Armazenamento em Nuvem Obrigatório:** Os arquivos de áudio serão persistidos em volume local do Docker abstraído por uma interface `StorageProvider` (preparada para migração futura para S3/MinIO).

---

## 5. Critérios de Aceite do MVP (Definition of Done)

1. Gravar um monólogo de 2 minutos em japonês com prompt de contexto, receber a transcrição alinhada, o cálculo de WPM real, o mapa de pausas $> 1,2\text{s}$ e o feedback sobre os conectores-alvo.
2. Gravar uma frase em mandarim, visualizar a curva de pitch ($F_0$) extraída e exportar uma lacuna detectada diretamente para o Anki desktop via AnkiConnect com áudio anexado.
3. Executar um fluxo completo de roleplay de viagem em mandarim com pelo menos 3 turnos e validação automática de objetivos no LangGraph.
4. Suíte de testes unitários (domínio acústico/lexical) e testes de integração (repositórios PostgreSQL via Testcontainers) passando em pipeline de CI com `ruff` e `mypy --strict` sem erros.
