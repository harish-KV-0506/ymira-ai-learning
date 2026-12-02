# YmiRa — Learning for everyone

A separate web/API starter based on the YmiRa prototype. It keeps the AR, VR,
and life-skills demos, and connects the learning companion to an open-weight
model served on infrastructure you control.

This is **self-hosting an existing model**, not training a foundation model
from scratch. The default configuration uses
[`Qwen/Qwen2.5-7B-Instruct-AWQ`](https://huggingface.co/Qwen/Qwen2.5-7B-Instruct-AWQ)
through vLLM's OpenAI-compatible API. Review the model card and applicable
license terms before commercial distribution, fine-tuning, or other use.

## What is included

- `web/index.html` — the prototype UI and its AR, VR, and life-skills demos.
- `api/app/main.py` — a validated tutoring API and private model proxy.
- `compose.yaml` — API and vLLM services. Only the API port is published.
- `api/tests/` — tests for health, request validation, and tutor preferences.

## Run locally or on a GPU host

Requirements: Docker Compose, Linux, an NVIDIA GPU, and NVIDIA Container
Toolkit. A GPU with around 24 GB of VRAM is a practical starting point for the
quantized 7B model with the configured short context; measure memory and
latency on the exact hardware before using it with a class.

Copy `.env.example` to `.env` and replace `MODEL_API_KEY` with a generated,
long random secret. Never commit `.env` or share the model key.

```sh
docker compose up --build
```

By default, the app binds to `127.0.0.1:8000`. Open
<http://localhost:8000>. The model downloads several gigabytes of weights on
first start and may take a few minutes to become ready. Health check:
<http://localhost:8000/healthz>.

For an initial AWS EC2 GPU test, restrict the security group to your SSH IP and
use an SSH tunnel instead of exposing the app publicly:

```sh
ssh -L 8000:127.0.0.1:8000 ec2-user@YOUR_INSTANCE
```

Then open `http://localhost:8000` on your own computer. Do not bind the app to
`0.0.0.0` or open port 8000 to the public internet as-is.

## Cost-conscious AWS approach

For development, use a GPU instance only during scheduled testing and stop it
afterward. Stopped EC2 instances can still incur EBS storage, snapshot, and
other resource charges. Estimate current prices for your chosen AWS region:

`GPU instance hourly price × running hours + storage + snapshots + data transfer`

Use the [AWS EC2 pricing page](https://aws.amazon.com/ec2/pricing/on-demand/)
and AWS Pricing Calculator for live rates. This project does not create AWS
resources, and no cloud deployment has been run.

An always-on GPU will cost substantially more than occasional development.
Measure demand and response time first, then evaluate scheduled availability
versus a dedicated pilot. Keep the model endpoint private to the API.

## Test the API without a GPU

With Python 3.12:

```powershell
py -3.12 -m venv .venv
.venv\Scripts\Activate.ps1
pip install -r api/requirements.txt
pytest -q api/tests
```

On macOS/Linux, use `python3.12 -m venv .venv` and
`source .venv/bin/activate` instead. Tests do not download or run model weights.

## Privacy and responsible use

- Chat history is held in browser memory and is not stored by the starter API.
- The model runs in the model container; vLLM request logging is disabled.
- Operators of the cloud instance may still access system-level data; this is
  not a compliance or privacy certification.
- Do not enter personally identifying, medical, or other sensitive information.
- The tutor is educational support, not a therapist, clinician, or replacement
  for teachers.
- Life-skills scenarios are starter demos, not clinical or therapeutic
  guidance. Review them with educators, autistic people, and qualified
  accessibility professionals before real-world use.
- This is a prototype, not ready for deployment to children. Before a student
  pilot, add HTTPS, authentication, rate limiting, abuse monitoring, educator
  review, consent, and a documented data-retention policy.

## App stores

This web starter is not yet a native iOS or Android app. After the web
experience, privacy, and student safeguards are validated, a next milestone
can wrap the frontend with Capacitor and prepare store-specific builds.
