# Trabalho Final de DevOps - Parte 1

> Entrega do Checkpoint 1: consulte [CHECKPOINT-01.md](CHECKPOINT-01.md) para o fluxo
> `git push` → build → versionamento → publicação → staging e para a evidência automática
> de rollback.

Microsserviço HTTP completo, com testes automatizados, imagem Docker, pipeline de CI/CD e definições de deploy para Kubernetes e Nomad.

**Dupla:** Gustavo Henrique Moraes Filho e Veronica Rodrigues da Silva Franca.

## Visão geral

A aplicação é uma API FastAPI pequena e observável. Ela oferece documentação Swagger em `/docs`, metadados do trabalho, um endpoint de demonstração e endpoints separados para liveness e readiness.

| Endpoint | Finalidade |
|---|---|
| `GET /` | Metadados, versão e ambiente |
| `GET /health` | Liveness; não consulta dependências externas |
| `GET /ready` | Readiness após a inicialização |
| `GET /api/v1/info` | Informações do trabalho |
| `POST /api/v1/echo` | Validação de entrada e resposta JSON |
| `GET /docs` | Documentação interativa OpenAPI |

## Execução local

Requer Python 3.11 ou 3.12.

```bash
python -m venv .venv
source .venv/bin/activate  # Windows PowerShell: .venv\Scripts\Activate.ps1
python -m pip install -r requirements-dev.txt
uvicorn app.main:app --reload
```

Abra `http://localhost:8000/docs` ou teste:

```bash
curl -fsS http://localhost:8000/health
```

## Testes e qualidade

```bash
ruff check .
pytest
```

O gate exige no mínimo 90% de cobertura. Qualquer falha de lint, teste ou cobertura encerra o job com código diferente de zero e impede as etapas seguintes.

## Docker

```bash
docker build --build-arg APP_VERSION=1.0.0 -t devops-final:1.0.0 .
docker run --rm -p 8000:8000 devops-final:1.0.0
```

Ou com Compose:

```bash
docker compose up --build -d
docker compose ps
curl -fsS http://localhost:8000/health
docker compose down
```

Decisões importantes do `Dockerfile`:

- build multi-stage: dependências são montadas no estágio builder e apenas o ambiente pronto chega ao runtime;
- base com versão fixa e tag de aplicação imutável;
- usuário sem privilégios (`UID/GID 10001`), `CMD` em forma exec e logs em stdout;
- healthcheck sem instalar `curl`, mantendo a imagem enxuta;
- `.dockerignore` exclui Git, caches, testes, PDF e arquivos de ambiente.

## Pipeline CI/CD

O workflow [`.github/workflows/ci-cd.yml`](.github/workflows/ci-cd.yml) roda em Pull Requests,
pushes na `checkpoint-01` ou `main` e manualmente.

```text
test (Python 3.11 e 3.12)
  -> build único da imagem sha-<commit>
     -> deploy + smoke test no Kubernetes/kind
     -> validação do job Nomad
```

1. **Test:** instala dependências com cache, executa Ruff, testes, cobertura, renderiza os manifestos K8s e verifica a formatação HCL.
2. **Build:** só começa com os testes verdes, cria a versão `0.1.<run>-sha.<commit>`, constrói uma imagem `sha-<commit>`, sobe um container e testa `/health`; em pushes, publica essa imagem no GHCR com tag imutável.
3. **Artefato imutável:** a imagem aprovada é salva e publicada como artifact. O deploy não reconstrói a imagem.
4. **Deploy em staging:** cria um cluster kind efêmero no environment `staging`, carrega o artefato, aplica os manifestos, aguarda o rollout e testa `/ready` pelo Service.
5. **Rollback comprovado:** promove uma revisão candidata, executa `rollout undo`, verifica a versão respondida pela API e publica o log como artifact por 30 dias; depois restaura o candidato.
6. **Nomad:** valida semanticamente o arquivo de job com a CLI oficial.

Esse desenho segue o princípio **build once, deploy many**: o mesmo arquivo de imagem testado no build é promovido para o deploy.

## Kubernetes

Os arquivos estão em [`k8s/`](k8s/) e incluem Namespace, ConfigMap, Deployment, Service, HPA, Kustomization e configuração de cluster kind com três nós.

```bash
kind create cluster --name devops-local --config k8s/kind-config.yaml
docker build -t devops-final:local .
kind load docker-image devops-final:local --name devops-local
kubectl apply -k k8s
kubectl -n devops-final rollout status deployment/devops-api
kubectl -n devops-final port-forward service/devops-api 8080:80
curl -fsS http://localhost:8080/ready
```

O Deployment usa duas réplicas, RollingUpdate sem indisponibilidade, as três probes, requests/limits, filesystem somente leitura, capabilities removidas e token da ServiceAccount desativado. A liveness verifica apenas o processo; dependências pertencem à readiness. O HPA usa CPU sobre `requests.cpu`, como exige o cálculo de utilização.

Para rollback:

```bash
kubectl -n devops-final rollout history deployment/devops-api
kubectl -n devops-final rollout undo deployment/devops-api
```

## Nomad

O job [`nomad/app.nomad.hcl`](nomad/app.nomad.hcl) define duas instâncias, service discovery nativo, healthcheck, recursos, reinício controlado, rolling update, canário e `auto_revert`.

Com um agente Nomad e Docker disponíveis:

```bash
docker build -t devops-final:local .
nomad job validate nomad/app.nomad.hcl
nomad job plan -var='image=devops-final:local' nomad/app.nomad.hcl
nomad job run -var='image=devops-final:local' nomad/app.nomad.hcl
nomad job status devops-api
```

Rollback para uma versão anterior:

```bash
nomad job history devops-api
nomad job revert devops-api <versao>
```

## Segurança e configuração

Não há credenciais no repositório. Configuração não sensível entra por variáveis de ambiente/ConfigMap. Se uma credencial for adicionada no futuro, deve vir de GitHub Actions Secrets e de um gerenciador de segredos; nunca de um `Secret` Kubernetes em texto claro versionado.

## Mapa dos critérios de avaliação

| Critério | Evidência no repositório |
|---|---|
| Microsserviço e README | `app/`, testes, OpenAPI e este documento |
| Teste funcional | job `test`, matriz 3.11/3.12, Ruff, pytest e cobertura >= 90% |
| Build funcional | job `build`, Docker multi-stage, smoke test e artifact imutável |
| Deploy funcional | job `deploy-kubernetes`, rollout e smoke test reais em kind |
| Pipeline ponta a ponta | dependências explícitas `test -> build -> deploy`, sem reconstrução |
| Manifestos Kubernetes | `k8s/`: recursos completos e configuração kind versionada |
| Arquivo Nomad | `nomad/app.nomad.hcl`: job de serviço validável e com rollback |

## Estrutura

```text
app/                         código do microsserviço
tests/                       testes automatizados
.github/workflows/ci-cd.yml  pipeline CI/CD
k8s/                         manifestos Kubernetes
nomad/                       job HashiCorp Nomad
Dockerfile                   imagem OCI multi-stage
compose.yaml                 execução local reproduzível
```
