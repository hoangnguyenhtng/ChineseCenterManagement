# Chinese Teaching Center Management — Django

Django and Django REST Framework application for managing training-center CRM, academics, attendance, finance and staff.

**Repository:** `chinese-center-management-django`  
**Technology:** Python, Django, Django REST Framework, Docker Compose, templates  
**Visibility:** Public  

Development implementation with an end-to-end testing guide; not yet assessed for production readiness.

## Key features

- Lead and student workflow, classes and academics.
- Finance, invoices and payments, attendance and learning modules.
- Staff, notifications, audit and document workflows.

## Project workflow

CRM lead/student data → academic and attendance workflows → finance/staff records → admin/audit workflows.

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

Use the GitHub **Code** menu to copy the current clone URL, clone the repository, and open its root folder. Follow the environment and project-specific instructions below.

From the repository root, use an isolated development environment and the commands appropriate for your platform.

```bash
docker compose config
# Configure local environment according to .env.example.
docker compose up --build
```

Follow the documented end-to-end test procedure. Never include real learner records, contact details or financial information in a public repository. Review role permissions and deployment security before use.

## Verification checklist

Use the documented E2E procedure with test learner records, verify role boundaries and critical invoice/attendance paths. Do not treat a development run as production acceptance.

These are recommended verification steps, not a claim that this README update executed builds, tests or device integration. Record the environment, inputs and observed results before relying on the project.

## License and attribution

No root-level license file was found during this review. Do not assume permission to redistribute; retain original credits and check licenses in nested projects, external libraries and assets.
