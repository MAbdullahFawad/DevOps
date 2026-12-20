# Signal | TON-IoT network flow analysis

Muhammad Abdullah Fawad · 232052 · Air University Islamabad

[Project PDF](docs/Signal-Project.pdf) · [HTTPS demo](https://signal.13-211-35-29.sslip.io) · [Release](https://github.com/MAbdullahFawad/DevOps/releases/tag/v1.1.0) · [Manuscript](paper/Journal_Manuscript.pdf) · [Actions](https://github.com/MAbdullahFawad/DevOps/actions)

Use public sample data only. The IP-only fallback uses HTTP and its public IPv4 can change after a stop and start. Select **Load sample**, then **Analyze flow**. The supplied flow should return the password class with ten probabilities. This is a research classification, not evidence of an actual incident.

## Study

Following [Moustafa's network testbed paper](https://doi.org/10.1016/j.scs.2021.102994), we investigate label alignment and class imbalance in network flow classification. The [dataset mirror](https://huggingface.co/datasets/codymlewis/TON_IoT_network) exceeds 100 MB uncompressed. See [sample](dataset/sample.json), [dictionary](dataset/data_dictionary.csv), [benchmark notebook](TON_IoT_Research_Benchmark.ipynb) and [current evaluation](evaluation.json).

The prior standalone builder retained labels by position after deleting duplicates, misaligning 59,858 records. The corrected builder takes labels from the retained rows and restores XSS. A seed-42 stratified 80/20 split yields 152,379 training and 38,095 test examples. LightGBM achieved 99.04% accuracy and 96.83% macro-F1 versus 96.18% and 92.11% for a depth-eight tree. MITM recall was 76.92%. Historical root CSVs include earlier experiments. Use evaluation.json for current per-class results. No independent site validation has been conducted.

To retrain in an isolated Python 3.12 environment, run `pip install -r backend/requirements.txt -r backend/requirements-models.txt datasets` followed by `python make_bundle.py`. Only load trusted pickle files. The trained artifact is included for CPU deployment.

## Architecture and demonstration

```mermaid
flowchart LR
  A[Browser] -->|HTTPS 443| C[Caddy on Ubuntu]
  C -->|loopback 8080| W[Angular and Nginx]
  W -->|REST /api| P[PHP 8.3 and Apache]
  P -->|private bridge| M[Flask and LightGBM]
  P -->|notebook| D[(SQLite volume)]
  M --> R[Read-only trained model]
```

Open **Research notebook** on HTTPS or localhost. Register a disposable alias, sign out and sign back in. Load the sample, analyze it and choose **Save result**. Reopen the notebook and select the timestamped record for the class distribution. Only the owner can retrieve that record. The notebook lists the 30 most recent results. Signing out ends the session. Use a unique test password and public fixtures. This course demo has no account recovery or automated deletion policy.

PHP handles POST register, login, logout and records, plus GET session, records and records/{id}. Account writes require JSON and the configured browser origin. The session cookie is HTTP-only, SameSite Strict and Secure on HTTPS. The model service has no public port. SQLite stores password hashes and prediction outputs in the research volume. The session expires after 30 minutes of inactivity or when the PHP container is replaced.

## Run locally

Copy .env.example to .env for custom ports and origins. Run from the repository root.

```sh
docker compose up -d --build
docker compose ps
curl -fsS localhost:4200/api/health
curl -fsS -H 'Content-Type: application/json' --data-binary @dataset/sample.json localhost:4200/api/predict
docker compose down
```

Angular 22 builds into Nginx. Nginx forwards /api to Apache and PHP 8.3. PHP checks methods, size and payload structure before contacting the private Gunicorn/Flask model. GET routes are health, sample, schema and results. POST predict takes one JSON record. Only the frontend port is published on loopback.

## Verification and release

* [PHP CI](.github/workflows/backend-ci.yml) checks Composer, syntax, PHPUnit and image build on PHP changes. Locally run composer install and vendor/bin/phpunit RoutesTest.php in backend-php.
* [Angular CI](.github/workflows/frontend-ci.yml) checks types, unit tests and production output independently. In frontend run npm ci, npm run lint, npm test and npm run build with Node 24.
* [Integration](.github/workflows/integration-e2e.yml) starts Compose, waits for the schema, submits a sample in Chromium, validates the result and uploads a screenshot. It runs Ansible twice. Any failure blocks the dependent deployment job. GitHub Pages hosts a static preview only.
* The Sydney deployment uses Ubuntu 24.04, t3.small and 12 GiB encrypted gp3. Only TCP 80 and 443 are public. The original cloud-init installation added Docker, Compose and Ansible. The notebook release used EC2 Instance Connect with temporary single-address SSH access removed immediately after connection. On this host, install Caddy and copy ops/Caddyfile to /etc/caddy/Caddyfile. Run bash deploy.sh from /opt/signal and restart Caddy. For another host, replace the IP and hostname in both files. The IP-only fallback at http://13.211.35.29 is for anonymous samples. The optional subsequent SSM job requires SIGNAL_INSTANCE and SIGNAL_ROLE repository variables, a scoped OIDC role and SSM-managed host. No access keys are stored here.
* On a Linux Docker host with Ansible and community.docker installed, run `cd ansible` then `ansible-playbook -i inventory.ini install_monitoring.yml` twice. The second recap should show changed=0 for signal-api, signal-web and signal-engine. Repeat after replacing containers.
* For the 15-page IEEEtran two-column study, import [the complete LaTeX bundle](paper/Signal-Overleaf.zip) into Overleaf or run `tectonic paper/Journal_Manuscript.tex`. The older paper/main.tex is historical. See paper/audit.py for paired bootstrap, grouped refit, calibration and feature ablation. Run python paper/figures.py after the audit to regenerate the vector plots. Run python paper/probe.py with Playwright and Chrome installed to repeat HTTP measurements and browser checks on the public fixture. This overwrites the timing file. No journal submission is implied.

## Release evidence

[Final notebook and contrast checks](https://github.com/MAbdullahFawad/DevOps/actions/runs/50678078010) · [Monitoring package verification](docs/evidence/ansible-ci.txt). The feature/research-workspace branch advanced through develop to main. On main the research console workflow calls the reusable Compose acceptance job before Pages publication. A manual EC2 rollout checks the commit's successful acceptance result. The optional SSM job is disabled. The local build uses the explicit research bridge, version 1.1.0 images and the .env.example configuration. [Local Compose output](docs/evidence/compose.txt) · [EC2 services and Ansible recaps](docs/evidence/runtime.txt) · [Inbound rule export](docs/evidence/inbound.json).

| Independent PHP | Independent Angular | Compose and browser acceptance |
|---|---|---|
| [![PHP checks](docs/evidence/backend-ci.png)](https://github.com/MAbdullahFawad/DevOps/actions/runs/50677425604) | [![Angular checks](docs/evidence/frontend-ci.png)](https://github.com/MAbdullahFawad/DevOps/actions/runs/50677477917) | [![Browser checks](docs/evidence/integration-e2e.png)](https://github.com/MAbdullahFawad/DevOps/actions/runs/50677477915) |

![AWS inbound rules](docs/evidence/inbound.png)

![Public EC2 notebook and classification](docs/evidence/live.png)

## Manuscript citation

M. A. Fawad, “Label Alignment and Selective Prediction in TON-IoT Network Intrusion Detection,” Air University, Islamabad, Pakistan, Dec. 2026. Unpublished student manuscript. Intended venue: IEEE Internet of Things Journal. Typeset locally with the IEEEtran journal class. [LaTeX source](paper/Journal_Manuscript.tex) · [PDF](paper/Journal_Manuscript.pdf).

