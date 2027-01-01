# finopser

[![License](https://img.shields.io/github/license/drakeg/finopser)](https://github.com/drakeg/finopser/blob/main/LICENSE)


<!-- madmallard-badges:start -->
[![Python](https://img.shields.io/badge/Python-backend-3776AB?logo=python&logoColor=white)](backend/requirements.txt) [![Django](https://img.shields.io/badge/Django-6.1.4-092E20?logo=django&logoColor=white)](backend/requirements.txt) [![React](https://img.shields.io/badge/React-frontend-149ECA?logo=react&logoColor=white)](frontend/package.json) [![TypeScript](https://img.shields.io/badge/TypeScript-frontend-3178C6?logo=typescript&logoColor=white)](frontend/package.json) [![PostgreSQL](https://img.shields.io/badge/PostgreSQL-18-4169E1?logo=postgresql&logoColor=white)](compose.yaml) [![Redis](https://img.shields.io/badge/Redis-8-DC382D?logo=redis&logoColor=white)](compose.yaml)
[![Docker Compose](https://img.shields.io/badge/Docker-Compose-2496ED?logo=docker&logoColor=white)](compose.yaml) [![CI](https://github.com/drakeg/finopser/actions/workflows/ci.yml/badge.svg)](https://github.com/drakeg/finopser/actions/workflows/ci.yml) [![Tests](https://img.shields.io/badge/Tests-CI%20backend%20%7C%20frontend%20%7C%20CLI-555?logo=githubactions)](https://github.com/drakeg/finopser/actions/workflows/ci.yml) [![Releases](https://img.shields.io/github/v/release/drakeg/finopser?display_name=tag)](https://github.com/drakeg/finopser/releases)
[![Issues](https://img.shields.io/github/issues/drakeg/finopser)](https://github.com/drakeg/finopser/issues) [![Pull requests](https://img.shields.io/github/issues-pr/drakeg/finopser)](https://github.com/drakeg/finopser/pulls) [![Security advisories](https://img.shields.io/badge/Security-advisories-555?logo=github)](https://github.com/drakeg/finopser/security/advisories)
<!-- madmallard-badges:end -->

Self-hosted cloud governance and FinOps platform, initially focused on AWS, with Docker-first local deployment and an AWS-ready architecture.

> **Project status:** Active iterative development — see the current numbered sprint under `docs/agile/`.

## Local quick start

```bash
cp .env.example .env
docker compose up --build
```

The default web UI is available at `http://localhost:8080`. Both the web and backend host ports are configurable in `.env`.

See [`docs/development/getting-started.md`](docs/development/getting-started.md) for setup and troubleshooting.

## Hosted preview

See [hosted deployment setup](docs/development/vercel.md) for TLS configuration, a same-origin Vercel routing generator, and the preview acceptance checklist. Docker Compose is still the complete supported runtime; no live hosted preview is claimed.

## White-label appearance

Deployment administrators can set the public product name, tagline and accent in Administration. Organization owners and delegated admins can override these for their own signed-in members, including during guided setup. Blank fields inherit deployment defaults. Branding is persisted in the database and does not change required attribution or cloud data. See [branding settings](docs/development/branding.md).

## Current safety boundary

AWS onboarding and governance functionality have advanced beyond the initial foundation. Azure registration, runtime-only identity and isolated subscription lookup are under active Sprint 32 development; Azure validation is disabled by default and requires explicit operator configuration for a single organization. Azure inventory and cost sync remain disabled. In guided setup, organization owners/admins can remove an Azure preview registration without dependent records to recover its account slot, even if Azure validation is later disabled; audit history is retained. If the plan has capacity, they can instead add AWS without removing the preview.

## Project documentation

- [Sprint roadmap](SPRINTS.md)
- [Prioritized backlog](BACKLOG.md)
- [Agent standards](AGENTS.md)
- [Contributing](CONTRIBUTING.md)
- [Release policy](RELEASES.md)
- [Product vision](docs/agile/product-vision.md)
- [Product backlog](docs/agile/product-backlog.md)
- [Sprint process](docs/agile/sprint-process.md)
- [Coding standards](docs/development/coding-standards.md)
- [Definition of Ready](docs/agile/definition-of-ready.md)
- [Definition of Done](docs/agile/definition-of-done.md)
- [Architecture overview](docs/architecture/overview.md)
- [Domain model](docs/architecture/domain-model.md)
- [Security model](docs/security/security-model.md)
- [Testing strategy](docs/testing/strategy.md)
- [Sprint history](docs/agile/)
- [ADRs](docs/adr/README.md)
