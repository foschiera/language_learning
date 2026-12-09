# ADR-003: Integração Client-Side com AnkiConnect e Abstração de Armazenamento de Áudio

* **Status:** Aceito
* **Data:** 2026-12-09
* **Requisitos Relacionados:** RF02, RF09, RF11, RNF06, Non-Goals

## Contexto e Problema

Duas decisões de infraestrutura impactam diretamente a portabilidade do ambiente Docker Compose (`RNF06`) e a experiência diária de estudo:
1. **Exportação de *Speech Gaps* para o Anki (`RF09`):** O Anki Desktop com o plugin *AnkiConnect* expõe uma API HTTP local na máquina hospedeira (`http://localhost:8765`). Como o backend e o worker rodam isolados dentro de containers Docker, acessar o `localhost` do host a partir de um container exige configurações de rede dependentes de sistema operacional (ex.: `host.docker.internal` ou `network_mode: host` no Linux), quebrando o isolamento de rede.
2. **Persistência de Arquivos de Áudio:** O sistema gera arquivos `.wav` das gravações do usuário e áudios sintetizados (TTS) para respostas do NPC e cartões do Anki. Precisamos de simplicidade local no MVP sem inviabilizar uma migração futura para object storage em nuvem (S3/MinIO).

## Alternativas Consideradas

### Para o AnkiConnect:
* **Alternativa A1 — Proxy via Backend Docker:** O backend envia requisições HTTP para o host. *Descartada* por introduzir acoplamento de rede entre containers Docker e o sistema operacional do host e exigir exposição de portas sensíveis do Anki.
* **Alternativa A2 — Integração Direta Client-Side (Navegador -> `localhost:8765`):** O frontend React realiza chamadas `fetch` diretamente para a API local do AnkiConnect no dispositivo do usuário.

### Para o Armazenamento de Áudio:
* **Alternativa S1 — Caminhos de arquivo (`pathlib.Path`) acoplados ao sistema de arquivos:** Salvar paths locais diretamente nas entidades e rotas. *Descartada* por dificultar testes e acoplar o sistema ao disco local.
* **Alternativa S2 — Volume Docker Local atrás da interface `StorageProvider`:** Persistir arquivos em um volume montado no Docker Compose no MVP, encapsulado por um contrato orientado a chaves/URIs.

## Decisão

1. **AnkiConnect Client-Side (`Alternativa A2`):**
   * Toda comunicação com o AnkiConnect é encapsulada no serviço `frontend/src/services/ankiConnect.ts`.
   * Quando o usuário clica em *"Exportar para Anki"* em um `SpeechGap`, o frontend recebe do backend os dados estruturados (gatilho contextual, frase corrigida, leitura/Pinyin e URL/base64 do áudio TTS) e dispara a action `addNote` diretamente para `http://localhost:8765`.
   * O frontend inclui verificação de disponibilidade (`version` check no AnkiConnect) para exibir feedback claro caso o Anki Desktop esteja fechado.
2. **Storage Abstraído por `StorageProvider` (`Alternativa S2`):**
   * O domínio define `StorageProvider` (`save_audio(key, data, content_type) -> str`, `get_audio_bytes(key) -> bytes`, `get_public_url(key) -> str`).
   * O MVP utiliza `LocalVolumeStorageAdapter` gravando em um volume compartilhado entre os containers `api` e `worker`, enquanto a API serve os arquivos via endpoint estático autenticado.

## Consequências

* **Positivas:**
  * Elimina completamente hacks de rede no Docker Compose para alcançar o Anki Desktop no Linux/Windows.
  * Funciona naturalmente em um cenário futuro de deploy remoto (onde o backend roda em um servidor cloud e o navegador do usuário continua falando localmente com seu próprio Anki Desktop).
  * Trocar o volume local por MinIO ou AWS S3 exigirá apenas a implementação de `S3StorageAdapter`.
* **Negativas / Trade-offs:**
  * Exige que o usuário adicione a origem do frontend (ex.: `http://localhost:5173`) na lista `webCorsOriginList` das configurações do plugin AnkiConnect no Anki Desktop.
  * O arquivo `docker-compose.yml` precisa montar o mesmo volume de mídia tanto no container `api` quanto no `worker` para que ambos acessem os arquivos `.wav` gravados.

