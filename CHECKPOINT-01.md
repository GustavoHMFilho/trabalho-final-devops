# Checkpoint 1 — CI/CD e rollback

Este repositório atende ao checkpoint com uma esteira acionada automaticamente por
qualquer `git push` para `checkpoint-01` (e também para `main`). Não há aprovação manual
configurada no ambiente `staging`.

## Fluxo entregue

```text
git push
  -> lint + testes + cobertura >= 90%
  -> versão 0.1.<run>-sha.<commit>
  -> build único da imagem OCI
  -> smoke test da imagem
  -> publicação imutável no GHCR (sha-<commit>)
  -> promoção do mesmo artefato para o environment staging
  -> smoke test
  -> rollback automático demonstrado e verificado
  -> restauração do candidato em staging
```

O deploy baixa o arquivo OCI produzido pelo job de build; ele não reconstrói a imagem.
Isso torna explícita a **promoção de artefato** (`build once, deploy many`). A estratégia
do Deployment é `RollingUpdate`, com duas réplicas, `maxUnavailable: 0`, probes e histórico
de revisões.

## Evidência do rollback

O job **Promover para staging e provar rollback** cria uma revisão de base, promove o
candidato e executa `kubectl rollout undo`. Em seguida consulta a própria API e exige que
a versão observada seja a versão de base. Uma falha nessa verificação deixa o job vermelho.

Ao final de cada execução, a página do workflow mostra o resumo **Staging e rollback** e
anexa o artifact `rollback-evidence-<commit>`, retido por 30 dias. O log contém:

```text
candidate_version=sha-<commit>
rollback_verified=true
rollback_version=baseline-<run-id>
staging_final_version=sha-<commit>
```

Para avaliar, abra a execução vinculada ao commit do PR, entre no job de staging e baixe
o artifact de evidência. A última promoção é intencional: depois de provar que é possível
voltar, a versão candidata fica novamente implantada no ambiente de staging da execução.

## Rollback operacional

Em um cluster persistente, o mesmo procedimento é:

```bash
kubectl -n devops-final rollout history deployment/devops-api
kubectl -n devops-final rollout undo deployment/devops-api
kubectl -n devops-final rollout status deployment/devops-api --timeout=120s
```

As migrações de banco não se aplicam a esta versão do serviço porque ele não possui banco
de dados. Ao adicionar persistência, a regra é usar migrações *expand/contract*: primeiro
adicionar estruturas compatíveis, depois implantar o código e só remover estruturas antigas
em uma entrega posterior, preservando a possibilidade de rollback.
