## Resumo

<!-- Descreva de forma objetiva o que foi alterado e o porquê. -->

## Rastreabilidade

- **RFC / Requisitos:** <!-- ex.: RF04, RNF04 -->
- **ADRs relacionados:** <!-- ex.: ADR-001, ADR-002, ADR-003 -->

## Tipo de mudança

- [ ] `feat`: nova funcionalidade
- [ ] `fix`: correção de bug
- [ ] `refactor`: refatoração sem alteração funcional
- [ ] `docs`: documentação / ADRs / C4
- [ ] `test`: adição ou ajuste de testes
- [ ] `ci` / `chore`: CI, qualidade, infraestrutura ou dependências

## Checklist de Qualidade e Arquitetura

- [ ] **Pureza do domínio (`RNF04` / `ADR-002`):** nenhum import de framework/infraestrutura em `backend/src/language_learning/domain/`
- [ ] **Backend:** `ruff check`, `ruff format --check`, `mypy --strict` e `lint-imports` passando
- [ ] **Testes Backend:** testes unitários (`pytest -m unit`) e de integração (`pytest -m integration`, quando aplicável) atualizados e passando
- [ ] **Frontend:** `npm run lint`, `npm run format:check`, `npm run typecheck` e `npm run test` passando
- [ ] **Observabilidade (`RNF05`):** novos passos de pipeline registram métricas de latência em log estruturado (quando aplicável)
- [ ] **Sem segredos expostos:** chaves de API/tokens não foram commitados
