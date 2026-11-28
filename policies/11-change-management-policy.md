---
policy_id: ACME-POL-011
title: Change and Configuration Management Policy
organisation: ACME Bank
version: "2.4"
owner: CIO
approved_by: Information Security Steering Committee
effective_date: 2026-03-01
next_review: 2027-03-01
classification: Internal
---

# Change and Configuration Management Policy

> ACME Bank is a fictional organisation. This document was written for a portfolio demonstration and is not legal or regulatory advice.

## 1. Purpose
This policy ensures that changes to ACME Bank production systems are assessed, approved, tested and implemented in a controlled manner that minimises risk to security, availability and data integrity.

## 2. Scope
Applies to all changes to production applications, infrastructure, network devices, databases, cloud configurations and security tools, whether performed by ACME Bank staff or third parties.

## 3. Roles and Responsibilities
- **Change Advisory Board (CAB):** reviews and approves normal and major changes; includes IT, Information Security and business representatives.
- **Change Requesters/Implementers:** document, test and implement changes.
- **Change Manager:** administers the change process and reports on change metrics.

## 4. Policy Statements
### 4.1 Change Types
Changes are categorised as **Standard** (pre-approved, low-risk, repeatable), **Normal** (requiring CAB or delegated approval) or **Emergency** (required urgently to restore service or address a critical vulnerability).

### 4.2 Change Requests
All changes are recorded in the IT service management (ITSM) system with a description, business justification, risk and impact assessment (including security impact), implementation plan, test evidence and back-out plan.

### 4.3 Approval and Segregation of Duties
Normal changes require approval by the CAB or a delegated approver before implementation. Developers may not promote their own code to production; deployments are performed by automated CI/CD pipelines with enforced approvals or by separate operations staff.

### 4.4 Testing
Changes are tested in a non-production environment that reflects production before deployment. Test results and user acceptance are documented. Security-relevant changes undergo security review.

### 4.5 Emergency Changes
Emergency changes may be implemented with approval from an on-call senior IT manager and are retrospectively reviewed and approved by the CAB within 2 business days.

### 4.6 Environment Separation
Development, test and production environments are logically or physically separated, with access controls that prevent developers from having standing write access to production.

### 4.7 Post-Implementation Review and Unauthorised Changes
Changes are verified after implementation. File integrity monitoring and configuration monitoring detect unauthorised changes to critical systems, which are investigated as potential security incidents.

### 4.8 Configuration Management
Baseline configurations for systems are maintained in a configuration management database (CMDB) and infrastructure-as-code repositories under version control.

## 5. Exceptions
Exceptions to this policy must be requested through the GRC platform with a business justification, risk assessment and proposed compensating controls. Exceptions are approved by the policy owner and the CISO, are time-bound to a maximum of 12 months, and are recorded in the risk register.

## 6. Compliance and Enforcement
Compliance with this policy is monitored by the policy owner, Information Security and Internal Audit. Violations may result in disciplinary action in accordance with ACME-POL-015, up to and including termination of employment or contract.

## 7. Related Documents
ACME-POL-001, ACME-POL-012, ACME-POL-013.
