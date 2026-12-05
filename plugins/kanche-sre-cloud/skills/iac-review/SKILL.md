---
name: iac-review
description: Audit Terraform, Kubernetes manifests, Dockerfiles, and cloud configs for security hardening and FinOps efficiency.
---

# /kanche-sre-cloud:iac-review

**Summary.** Static security and FinOps review of Infrastructure-as-Code (`*.tf`, `k8s/*.yaml`, `Dockerfile*`, `docker-compose*.yml`) (`@cloud-infra`).

## Steps

1. **Locate IaC Files:** Scan workspace for Terraform, Kubernetes, Helm, and Docker definitions.
2. **Security Audit:** Flag root/privileged containers, `0.0.0.0/0` ingress, wildcard IAM (`*`), unencrypted storage, and `:latest` unpinned images.
3. **FinOps Review:** Flag missing resource `requests`/`limits`, unconfigured autoscaling, or oversized instance defaults.
4. **Emit Findings:** Return prioritized severity table with exact file/line fixes (never run `terraform apply` autonomously).
