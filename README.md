# Chinese Teaching Center Management

Django and Django REST Framework application for managing training-center CRM, academics, attendance, finance and staff.

Development implementation with an end-to-end testing guide; not yet assessed for production readiness.

## Key features

- Lead and student workflow, classes and academics.
- Finance, invoices and payments, attendance and learning modules.
- Staff, notifications, audit and document workflows.

## Repository structure

| Path | Purpose |
| --- | --- |
| [`apps/`](apps/) | Domain applications |
| [`config/`](config/) | Django settings and routing |
| [`requirements/`](requirements/) | Environment-specific dependencies |
| [`templates/`](templates/) | Server-rendered views |
| [`compose.yaml`](compose.yaml) | Local Docker stack |
| [`QUY_TRINH_KIEM_THU_E2E.md`](QUY_TRINH_KIEM_THU_E2E.md) | End-to-end test procedure |

## Getting started

From the repository root, use an isolated development environment and the commands appropriate for your platform.

```bash
docker compose config
# Configure local environment according to .env.example.
docker compose up --build
```

Follow the documented end-to-end test procedure. Never include real learner records, contact details or financial information in a public repository. Review role permissions and deployment security before use.

## Validation and maintenance

The README describes the existing files and documentation. Runtime behavior, dependencies and deployment readiness need to be verified in the target environment before relying on this project.
