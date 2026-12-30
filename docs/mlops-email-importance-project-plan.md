# MLOps learning project — email importance classifier

**Goal:** End-to-end practice from laptop → local K8s → cloud (AKS/EKS) with production patterns (private networking, SSO, CI/CD, backups).

**Problem (v1):** Given email metadata + subject/body (or snippet), predict **importance / seriousness** (e.g. low · normal · high · urgent, or binary serious vs not).

**Non-goals for early phases:** Real Gmail/O365 ingestion (use CSV/JSON fixtures first), multi-tenant SaaS, legal hold.

---

## What you will learn (map)

| Area | You touch it in |
|------|------------------|
| Train/serve split, FastAPI, contracts | Phase 1 |
| Data + model versioning (DVC) | Phase 2 |
| Experiment tracking + registry (MLflow) | Phase 3 |
| Containerize, K8s deploy, probes, HPA | Phase 4 |
| Observability, drift, retrain triggers | Phase 5 |
| CI/CD, GitOps, promotion gates | Phase 6 |
| Cloud: VPC, private endpoints, ALB/AGW, AKS/EKS | Phase 7 |
| SSO (OIDC), secrets, Postgres HA/backups | Phase 7–8 |

---

## Recommended stack (cost-aware)

| Layer | Local / cheap | Production target |
|-------|----------------|-------------------|
| Language | Python 3.11+ | same |
| Train | `train.py`, scikit-learn / LightGBM (start simple) | + scheduled retrain job |
| API | FastAPI `app.py` | + auth, rate limit |
| Model format | `.pkl` or ONNX | MLflow pyfunc / custom |
| Data store | Files + SQLite | Postgres (labels, audit) |
| Artifact storage | `./artifacts` | S3 / Azure Blob (+ MinIO locally) |
| Data versioning | Git LFS (tiny) → **DVC** | DVC remote = Blob/S3 |
| Experiments | none → **MLflow** | MLflow behind SSO |
| Orchestration | shell/Makefile | K8s CronJob / Argo Workflows (later) |
| Local K8s | **kind** (or k3d) | AKS / EKS |
| Local “S3” | **MinIO** in kind | Managed object storage |
| Ingress | kind + port-map | ALB (AWS) / App Gateway (Azure) |
| CI/CD | **GitHub Actions** (free tier) | same + OIDC to cloud |
| Monitoring | Prometheus + Grafana (kube-prom stack) | + MLflow metrics, alert rules |
| DB backup | none → `pg_dump` CronJob | Velero / managed backup |

---

## Repo layout (create early, grow by phase)

```text
email-importance-mlops/
  README.md
  pyproject.toml / requirements.txt
  Makefile                    # train, serve, test, dvc-push, docker-build
  data/
    raw/                      # gitignored; DVC-tracked
    processed/
  notebooks/                  # optional EDA only
  src/
    email_importance/
      config.py
      features.py
      train.py
      evaluate.py
      inference.py
      schemas.py              # Pydantic request/response
  tests/
  artifacts/                  # gitignored; local or MLflow
  docker/
    Dockerfile.train
    Dockerfile.api
  k8s/
    base/                     # Kustomize
    overlays/local|staging|prod
  dvc.yaml
  .github/workflows/
  docs/
    architecture.md
    runbooks.md
```

---

## ML problem definition (lock before Phase 1)

1. **Label schema:** e.g. `importance: 0–3` or `is_serious: bool` + `confidence`.
2. **Input features (v1):** `from`, `subject`, `body_text` (truncated), `has_attachment`, `hour_utc`, `thread_depth` (synthetic OK).
3. **Dataset:** Start with [Enron](https://www.cs.cmu.edu/~enron/) or Kaggle email spam/ham sets; **relabel** a subset for “importance” OR generate synthetic labels with rules (for learning only; replace with human labels later).
4. **Metrics:** F1 macro, confusion matrix, calibration; **business metric:** % urgent caught at fixed false-positive rate.
5. **API contract:** `POST /v1/classify` JSON in/out; version header `X-Model-Version`.

---

## Architecture by phase

### Phase 0 — Bootstrap (½–1 day)

- [ ] Repo + venv + lint (ruff) + pytest
- [ ] Sample data in `data/raw/`
- [ ] `schemas.py` + golden JSON fixtures for tests

**Exit:** `pytest` green; no ML yet.

---

### Phase 1 — Local train + artifact + curl API (your idea)

**Do:**

- [ ] `train.py` → writes `artifacts/model.pkl`, `metrics.json`, `metadata.json` (git commit hash, data hash)
- [ ] `app.py` (FastAPI) loads latest artifact from path; `POST /v1/classify`
- [ ] `curl` / HTTPie; basic unit test on handler

**Architecture:**

```text
[train.py] --> artifacts/model.pkl
                    |
[app.py:8000] <-- load on startup (or hot-reload path)
     ^
   curl
```

**Exit:** One command train, one command serve, classify via curl.

**Add (easy wins you might skip):**

- [ ] `GET /health`, `GET /ready` (model loaded?)
- [ ] Pin `random_seed`; log metrics to stdout JSON

---

### Phase 2 — DVC + object storage (MinIO or Blob)

**Do:**

- [ ] `dvc init`; track `data/` and optionally `artifacts/`
- [ ] Remote: **MinIO** in Docker (S3 API) OR Azure Blob remote
- [ ] `dvc repro` pipeline in `dvc.yaml`: `prepare` → `train` → `evaluate`
- [ ] Train reads only DVC-pulled data; CI later will `dvc pull`

**Architecture:**

```text
[Dev] --dvc push--> [MinIO / Blob]
                         ^
[train.py] --dvc pull-----|
```

**Exit:** Fresh clone + `dvc pull` + `dvc repro` reproduces model.

**You were missing:**

- [ ] **Data validation** (Great Expectations or pydantic on parquet schema) — even 5 checks
- [ ] Separate **model artifact** from **data** in remotes (different paths/buckets)

---

### Phase 3 — MLflow on kind (experiments + registry)

**Do:**

- [ ] Helm or manifests: MLflow server + **Postgres** backend store + **MinIO** artifact store
- [ ] `train.py` logs params, metrics, artifacts to MLflow; **register** model `email-importance`
- [ ] Promote stages: `Staging` → `Production` (manual at first)
- [ ] `app.py` loads model **by registry URI** or version env var

**Cluster layout (recommended for learning — single kind cluster):**

```text
kind cluster "mlops-learn"
  ns: minio          -> MinIO (S3)
  ns: mlflow         -> MLflow + Postgres
  ns: email-ml       -> (Phase 4) API deployment
```

**Exit:** MLflow UI shows runs; API uses `models:/email-importance/Production`.

**You were missing:**

- [ ] MLflow **auth** placeholder (basic auth locally; SSO in Phase 7)
- [ ] DB migrations / MLflow version pinned in requirements
- [ ] Backup job for Postgres (pg_dump → MinIO) — script only is fine locally

---

### Phase 4 — Model deployment on Kubernetes (local)

**Do:**

- [ ] `Dockerfile.api` multi-stage; non-root user
- [ ] Deployment: env `MLFLOW_TRACKING_URI`, `MODEL_URI`, resource requests/limits
- [ ] Service + Ingress (or NodePort for kind)
- [ ] **Liveness** `/health`, **readiness** `/ready`
- [ ] ConfigMap for non-secret config; Secret for MLflow tokens (later)

**Optional same cluster:**

- [ ] **Batch train** as Kubernetes `Job` or `CronJob` writing to MLflow

**Exit:** `kubectl apply -k overlays/local`; curl through Ingress.

**You were missing:**

- [ ] **HPA** on CPU or custom metric (request latency)
- [ ] **Two replicas** + PDB when you simulate prod
- [ ] Init container or startup probe if model download is slow

---

### Phase 5 — “Production habits” on local cluster (before cloud)

**Do:**

- [ ] **Prometheus** metrics: `predict_latency`, `predict_total`, labels by `model_version`
- [ ] **Structured logging** (JSON) with `request_id`
- [ ] **Drift stub:** log feature distributions; weekly notebook or Evidently report
- [ ] **Shadow mode:** optional endpoint that logs but does not affect user (concept)
- [ ] Runbook: rollback model version in MLflow + restart Deployment

**Exit:** Grafana dashboard; documented rollback.

**You were missing:**

- [ ] **Alerting** rule (e.g. error rate > 5%)
- [ ] **Load test** (locust/k6) baseline RPS
- [ ] **Model card** `docs/model-card.md` (data, limits, ethics)

---

### Phase 6 — CI/CD (free)

**GitHub Actions (typical):**

| Workflow | Trigger | Steps |
|----------|---------|--------|
| `ci.yml` | PR | lint, pytest, build Docker (no push) |
| `train.yml` | manual / schedule | `dvc pull`, train, log MLflow (secrets), optional register |
| `cd-staging.yml` | tag `v*` | build push to GHCR, deploy to kind via kubectl (or skip deploy in CI) |
| `cd-prod.yml` | manual approval | promote MLflow model + deploy (later cloud) |

**Secrets:** `AWS_ROLE` / `AZURE_CREDENTIALS` via OIDC (Phase 7); for local use repo secrets for MinIO keys.

**You were missing:**

- [ ] **Promotion gates:** CI fails if metric < threshold vs baseline
- [ ] **SBOM / image scan** (Trivy free)
- [ ] **Infra GitOps** — see **Phase 6b** below (manifests → cluster, Traefik, local TLS)

---

### Phase 6b — Infra as code + GitOps + Traefik (local “prod-like” edge)

**Goal:** Manifests in Git are the source of truth; changes roll out to your **local kind** cluster; HTTPS on a **fake corporate domain** without buying a public cert; workloads stay **internal** except through the ingress controller (private-subnet pattern).

#### Can GitHub Actions manage infra on a local cluster?

| Approach | Sync on manifest change | Reaches local kind? | Production analogue |
|----------|-------------------------|---------------------|---------------------|
| **A — Argo CD** (on cluster) | Yes — watches Git, auto-sync | Yes — cluster pulls from GitHub | **Recommended** — Flux/Argo on AKS/EKS |
| **B — GH Actions + `kubectl apply`** | On push to `main` (paths: `k8s/**`) | **Only** with **self-hosted runner** on your LAN, or tunnel | Cloud: OIDC + `az aks command-invoke` / private runner |
| **C — GH Actions (hosted) + manual** | `workflow_dispatch` | You copy artifacts — not true GitOps | N/A |

**Recommended learning path:** **Argo CD** for continuous deploy + **GitHub Actions** for `kubectl validate` / `kustomize build` / policy checks on every PR. Same manifests later go to AKS with a different Kustomize overlay.

```text
[GitHub: k8s/overlays/local]
        |
        |  PR --> GHA: kubeconform, kustomize build, conftest (optional)
        |
        v
[Argo CD @ kind] ----sync----> Traefik / apps / MLflow
        ^
        |  optional: GHA self-hosted runner applies on tag (if you skip Argo)
```

#### kind cluster wired for Traefik (80/443 on localhost)

Create cluster with extra port mappings (one-time):

```yaml
# kind-config.yaml
kind: Cluster
apiVersion: kind.x-k8s.io/v1alpha4
nodes:
  - role: control-plane
    extraPortMappings:
      - containerPort: 80
        hostPort: 80
        protocol: TCP
      - containerPort: 443
        hostPort: 443
        protocol: TCP
```

```bash
kind create cluster --name mlops-learn --config kind-config.yaml
```

Install **Traefik** as ingress controller (Helm):

```bash
helm repo add traefik https://traefik.github.io/charts
helm upgrade --install traefik traefik/traefik -n ingress --create-namespace \
  --set ports.web.hostPort=80 \
  --set ports.websecure.hostPort=443 \
  --set service.type=NodePort
```

Use **IngressClass** `traefik` (or Traefik CRD `IngressRoute` — pick one style and stick to it; standard `Ingress` is fine for portability to AGIC/ALB later).

#### Local domain + TLS without purchasing a public cert

Pick an internal-only zone, e.g. **`*.mlops.local`** (not a real TLD you buy — never resolves on the public internet).

| Method | Use case |
|--------|----------|
| **mkcert** | Trust CA on your laptop; issue cert for `api.mlops.local`, `mlflow.mlops.local` |
| **cert-manager + self-signed `ClusterIssuer`** | Closer to K8s-native; browsers warn until you trust the CA |
| **Traefik default / dynamic tls store** | Quick test; less like prod |

**cert-manager (self-signed) sketch:**

```bash
kubectl apply -f https://github.com/cert-manager/cert-manager/releases/download/v1.14.0/cert-manager.yaml
# ClusterIssuer: selfSigned → Certificate per Ingress host
```

**Production parallel (Phase 7):** same **cert-manager** + **Let's Encrypt** or **private CA** on internal DNS; public only on ALB/AGW.

#### Ingress manifest (API) — standard Ingress + TLS

```yaml
# k8s/base/ingress-api.yaml
apiVersion: networking.k8s.io/v1
kind: Ingress
metadata:
  name: email-api
  annotations:
    cert-manager.io/cluster-issuer: selfsigned-issuer
spec:
  ingressClassName: traefik
  tls:
    - hosts: [api.mlops.local]
      secretName: api-mlops-local-tls
  rules:
    - host: api.mlops.local
      http:
        paths:
          - path: /
            pathType: Prefix
            backend:
              service:
                name: email-api
                port:
                  number: 8000
```

Service type **ClusterIP** only — no public Service; all traffic via Traefik (private-subnet style).

#### `curl` without editing `/etc/hosts` — `--resolve`

Forces the hostname to your laptop loopback where kind mapped 443:

```bash
curl -k --resolve api.mlops.local:443:127.0.0.1 \
  https://api.mlops.local/health

curl -k --resolve api.mlops.local:443:127.0.0.1 \
  -H "Content-Type: application/json" \
  -d '{"subject":"Urgent: audit","body":"..."}' \
  https://api.mlops.local/v1/classify
```

Optional: add to **`/etc/hosts`** (or Windows `hosts`):

```text
127.0.0.1 api.mlops.local mlflow.mlops.local
```

Then `curl https://api.mlops.local/...` works if mkcert/cert is trusted (`-k` only for self-signed).

#### Simulate “private subnet” on kind

```text
                    [Your PC :443 / :80]
                              |
                    [Traefik pod]  <-- only "edge"
                              |
         +--------------------+--------------------+
         |                    |                    |
   [email-api]          [mlflow]            [postgres]
   ClusterIP            ClusterIP             ClusterIP
         |                    |
   NetworkPolicy:       NetworkPolicy:
   ingress only from    ingress only from
   namespace ingress    traefik + email-ml
```

- **Default deny** `NetworkPolicy` in `email-ml` namespace; allow ingress from `ingress` namespace (Traefik) on app port.
- No `LoadBalancer` on app Services — **production pattern**.
- On **AKS private cluster**: nodes have no public IPs; **AGIC/App Gateway** or **internal LB** replaces Traefik — **same manifests**, different overlay (annotations, ingress class).

#### GitHub Actions workflows for infra

**1. `infra-validate.yml` (every PR — runs on GitHub-hosted runners)**

```yaml
# jobs: kustomize build overlays/local | kubeconform -kubernetes-version 1.29.0
```

**2. `infra-sync.yml` (choose one)**

- **Option A (Argo):** nothing to apply — Argo CD Application points at `k8s/overlays/local`; merge PR → auto-sync.
- **Option B (self-hosted runner):** on push to `main` and paths `k8s/**`:

```yaml
# runs-on: self-hosted  # machine with kubeconfig for kind
# steps: kubectl apply -k k8s/overlays/local
```

Store **kubeconfig** as a runner-local file, not in Git. For cloud later: **OIDC** + `azure/aks-set-context` or `aws eks update-kubeconfig`.

**3. Argo CD Application (declarative)**

```yaml
apiVersion: argoproj.io/v1alpha1
kind: Application
metadata:
  name: email-ml-local
  namespace: argocd
spec:
  project: default
  source:
    repoURL: https://github.com/<you>/email-importance-mlops.git
    targetRevision: main
    path: k8s/overlays/local
  destination:
    server: https://kubernetes.default.svc
    namespace: email-ml
  syncPolicy:
    automated:
      prune: true
      selfHeal: true
```

**Exit criteria (Phase 6b):**

- [ ] Change replica count or env in Git → cluster updates without manual `kubectl`
- [ ] `https://api.mlops.local/health` via Traefik + TLS (mkcert or cert-manager)
- [ ] `curl --resolve` documented in README
- [ ] NetworkPolicy blocks direct access to API pod except via Traefik
- [ ] PR checks validate manifests

---

### Phase 7 — Cloud MVP (AKS **or** EKS — pick one first)

**Pick one cloud for the learning path** (you already use Azure/AKS at work — AKS may be easier).

**Components:**

| Component | Azure sketch | AWS sketch |
|-----------|--------------|------------|
| Cluster | AKS private | EKS private |
| Registry | ACR | ECR |
| Artifacts | Storage Account + private endpoint | S3 private |
| DB | Azure Database for PostgreSQL | RDS Postgres |
| Ingress | Application Gateway + AGIC | ALB + Ingress Controller |
| MLflow | Helm on AKS + Blob artifact root | same on EKS + S3 |
| DNS/TLS | cert-manager + Let's Encrypt | same |
| SSO | Entra ID OIDC on MLflow ingress | Cognito / Entra |

**Network (production pattern):**

```text
Internet
   |
 [WAF / AGW / ALB]  (public)
   |
 [Ingress] --> email-api (private subnet)
                   |
            MLflow (SSO, private + selective ingress)
            Postgres (private endpoint only)
            Blob/S3 (private endpoint)
AKS/EKS API (private cluster + jumpbox / VPN / GitHub OIDC deploy)
```

**Exit:** HTTPS API classifies emails; MLflow UI only via SSO/VPN.

**You were missing:**

- [ ] **Key Vault / Secrets Manager** for DVC + MLflow + Postgres
- [ ] **Network policies** (API → MLflow only; deny egress except allowlist)
- [ ] **Workload Identity** (AKS) / IRSA (EKS) — no long-lived cloud keys in pods
- [ ] **Separate subscriptions/accounts** for dev vs prod (or resource groups)

---

### Phase 8 — Hardening & ops (true “prod level”)

- [ ] **Velero** (cluster + PVC backup) or managed backup for Postgres
- [ ] **Multi-AZ** node pools; **cluster autoscaler**
- [ ] **Separate clusters** vs namespaces: for learning, **one prod cluster / two namespaces** is OK; document when to split clusters
- [ ] **Disaster recovery:** restore MLflow DB + model artifacts; RTO/RPO doc
- [ ] **PII:** if real email ever used — redaction pipeline, retention policy, encryption at rest
- [ ] **Cost:** budgets/alerts; spot nodes for train jobs only
- [ ] **Compliance logging:** who promoted model, audit table in Postgres

---

## Should MinIO, MLflow, and API be one cluster or separate?

| Approach | When |
|----------|------|
| **Single kind cluster, 3 namespaces** | Phases 3–6 (learning, simplicity) |
| **Two clusters: “platform” (MLflow, MinIO) vs “apps”** | Closer to enterprise; more networking practice |
| **Managed MLflow (Azure ML / SageMaker)** | Less ops, less learning — skip for this project |

**Recommendation:** Single kind cluster until Phase 7; then **one AKS** with private networking, logical separation by namespace + network policy.

---

## Postgres roles

| Use | Phase |
|-----|--------|
| MLflow backend store | 3+ |
| App metadata (optional): prediction audit log, label feedback | 4+ |
| Backups: nightly dump to object storage | 5+ |
| HA / geo | 8 (managed Postgres) |

---

## Email-specific features (later phases)

- [ ] **Feedback loop:** `POST /v1/feedback` stores user correction → feeds retrain dataset (DVC)
- [ ] **Explainability (light):** top TF-IDF tokens or SHAP for tabular/text vectorizer
- [ ] **Rules layer:** Pydantic + regex for “CEO / legal / deadline” override (hybrid ML + rules)
- [ ] **Real connector (optional):** read-only IMAP sample folder — only after security review

---

## Time-boxed rough schedule (adjust to your pace)

| Phase | Duration (indicative) |
|-------|------------------------|
| 0–1 | 1 week |
| 2 | 3–5 days |
| 3 | 1 week |
| 4 | 1 week |
| 5 | 3–5 days |
| 6 | 1 week |
| 7–8 | 2–4 weeks |

---

## Phase checklist summary

| Phase | Deliverable |
|-------|-------------|
| 1 | `train.py` + local artifacts + FastAPI + curl |
| 2 | DVC + MinIO/Blob remote, reproducible pipeline |
| 3 | MLflow on kind + registered model |
| 4 | API on K8s + Ingress |
| 5 | Metrics, drift stub, runbooks |
| 6 | GitHub Actions CI/CD |
| 6b | Git manifests → Argo CD (or self-hosted GHA) + Traefik + local TLS + `curl --resolve` |
| 7 | AKS/EKS + private storage + AGW/ALB + SSO |
| 8 | Backups, HA patterns, security hardening |

---

## First concrete tasks (start tomorrow)

1. Create repo `email-importance-mlops` with layout above.
2. Download/locate dataset; define `importance` labels (even rule-based for v0).
3. Implement Phase 1 `train.py` + `app.py` + `tests/test_inference.py`.
4. Write `docs/architecture.md` — copy phase diagrams from this plan.

When you finish Phase 1, extend this file with **your** cluster names, URLs, and decisions (Azure vs AWS).