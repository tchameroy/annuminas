# Rebuild Documentation

## Purpose

The documents within this directory describe the process used to rebuild the Annuminas platform from bare metal.

These documents are not intended to be generic installation guides. Instead, they document the decisions, rationale, and procedures used to recreate this specific environment.

Where practical, automation is preferred through Ansible, Terraform, Kubernetes manifests, or other Infrastructure as Code tooling.

However, certain tasks, particularly those involving physical hardware or one time provisioning, are intentionally documented as manual procedures when automation would provide limited long term value.

## Goals

The objectives of these documents are to:

* Document the complete rebuild process.
* Record the reasoning behind implementation decisions.
* Minimize reliance on memory during future rebuilds.
* Clearly distinguish manual procedures from automated provisioning.
* Continuously reduce manual effort by identifying opportunities for future automation.

## Scope

These documents cover topics such as:

* Hypervisor installation
* Storage provisioning
* Virtual machine provisioning
* Kubernetes bootstrap
* Platform services
* Monitoring stack deployment
* Disaster recovery considerations

As Annuminas evolves, these documents should be updated to reflect changes in both the platform architecture and the rebuild process.
