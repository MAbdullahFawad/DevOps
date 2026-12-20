# Signal | TON-IoT network flow analysis

Muhammad Abdullah Fawad · 232052 · Air University Islamabad

[EC2 demo](http://13.211.35.29) · [Manuscript](paper/Journal_Manuscript.pdf) · [Actions](https://github.com/MAbdullahFawad/DevOps/actions)

Use public sample data only. The demonstration endpoint uses HTTP and its public IPv4 can change after a stop and start. Select **Load sample**, then **Analyze flow**. The supplied flow should return the password class with ten probabilities. This is a research classification, not evidence of an actual incident.

## Study

Following [Moustafa's network testbed paper](https://doi.org/10.1016/j.scs.2021.102994), we investigate label alignment and class imbalance in network flow classification. The [dataset mirror](https://huggingface.co/datasets/codymlewis/TON_IoT_network) exceeds 100 MB uncompressed. See [sample](dataset/sample.json), [dictionary](dataset/data_dictionary.csv), [benchmark notebook](TON_IoT_Research_Benchmark.ipynb) and [current evaluation](evaluation.json).

The prior standalone builder retained labels by position after deleting duplicates, misaligning 59,858 records. The corrected builder takes labels from the retained rows and restores XSS. A seed-42 stratified 80/20 split yields 152,379 training and 38,095 test examples. LightGBM achieved 99.04% accuracy and 96.83% macro-F1 versus 96.18% and 92.11% for a depth-eight tree. MITM recall was 76.92%. Historical root CSVs include earlier experiments. Use evaluation.json for current per-class results. No independent site validation has been conducted.

To retrain in an isolated Python 3.12 environment, run `pip install -r backend/requirements.txt -r backend/requirements-models.txt datasets` followed by `python make_bundle.py`. Only load trusted pickle files. The trained artifact is included for CPU deployment.

## Run locally

Copy .env.example to .env for custom ports and origins. Run from the repository root.

```sh
docker compose up -d --build
docker compose ps
curl -fsS localhost:4200/api/health
curl -fsS -H 'Content-Type: application/json' --data-binary @dataset/sample.json localhost:4200/api/predict
docker compose down
```

Angular 22 builds into Nginx. Nginx forwards /api to Apache and PHP 8.3. PHP checks methods, size and payload structure before contacting the private Gunicorn/Flask model. GET routes are health, sample, schema and results. POST predict takes one JSON record. Only the frontend port is published.

## Verification and release

* [PHP CI](.github/workflows/backend-ci.yml) checks Composer, syntax, PHPUnit and image build on PHP changes. Locally run composer install and vendor/bin/phpunit RoutesTest.php in backend-php.
* [Angular CI](.github/workflows/frontend-ci.yml) checks types, unit tests and production output independently. In frontend run npm ci, npm run lint, npm test and npm run build with Node 24.
* [Integration](.github/workflows/integration-e2e.yml) starts Compose, waits for the schema, submits a sample in Chromium, validates the result and uploads a screenshot. It runs Ansible twice. Any failure blocks the dependent deployment job. GitHub Pages hosts a static preview only.
* The initial Sydney deployment uses Ubuntu 24.04, t3.small, 12 GiB encrypted gp3 and a dedicated security group with TCP 80 inbound. Cloud-init installs docker.io, docker-compose-v2 and ansible, waits for the reviewed main release, clones into /opt/signal and runs bash deploy.sh as root. The optional subsequent SSM job requires SIGNAL_INSTANCE and SIGNAL_ROLE repository variables, a scoped OIDC role and SSM-managed host. No access keys are stored here.
* On a Linux Docker host with Ansible and community.docker installed, run `cd ansible` then `ansible-playbook -i inventory.ini install_monitoring.yml` twice. The second recap should show changed=0 for signal-api, signal-web and signal-engine. Repeat after replacing containers.
* For the 15-page IEEEtran two-column study, import [the complete LaTeX bundle](paper/Signal-Overleaf.zip) into Overleaf or run `tectonic paper/Journal_Manuscript.tex`. The older paper/main.tex is historical. See paper/audit.py for paired bootstrap, grouped refit, calibration and feature ablation. Run python paper/figures.py after the audit to regenerate the vector plots. Run python paper/probe.py with Playwright and Chrome installed to repeat HTTP measurements and browser checks on the public fixture. This overwrites the timing file. No journal submission is implied.
