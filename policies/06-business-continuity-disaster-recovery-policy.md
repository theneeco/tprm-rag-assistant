---
policy_id: ACME-POL-006
title: Business Continuity and Disaster Recovery Policy
organisation: ACME Bank
version: "2.6"
owner: Head of Operational Resilience
approved_by: Board Risk Committee
effective_date: 2026-03-01
next_review: 2027-03-01
classification: Internal
---

# Business Continuity and Disaster Recovery Policy

> ACME Bank is a fictional organisation. This document was written for a portfolio demonstration and is not legal or regulatory advice.

## 1. Purpose
This policy ensures that ACME Bank can continue to deliver critical banking services and recover IT systems within defined timeframes following a disruption, in line with FFIEC Business Continuity Management guidance and operational resilience expectations.

## 2. Scope
Applies to all business units, critical business services, supporting IT systems, facilities and critical third parties of ACME Bank.

## 3. Roles and Responsibilities
- **Head of Operational Resilience:** owns the business continuity management (BCM) program.
- **Business Unit Heads:** maintain and test business continuity plans for their areas.
- **CIO:** owns IT disaster recovery plans and capabilities.
- **Crisis Management Team:** executive team that directs response to major disruptions.

## 4. Policy Statements
### 4.1 Business Impact Analysis
A business impact analysis (BIA) is performed at least annually to identify critical business services, their dependencies (people, technology, facilities and third parties), maximum tolerable downtime, and recovery time objectives (RTOs) and recovery point objectives (RPOs).

### 4.2 Recovery Objectives
Systems are tiered according to the BIA. Tier 0 (core banking, payments, online and mobile banking) has an RTO of 4 hours and an RPO of 15 minutes. Tier 1 systems have an RTO of 24 hours and an RPO of 4 hours. Tier 2 systems have an RTO of 72 hours and an RPO of 24 hours.

### 4.3 Business Continuity Plans
Each business unit maintains a documented business continuity plan (BCP) describing workarounds, alternate work locations, staffing, communications and recovery procedures. Plans are reviewed and updated at least annually.

### 4.4 IT Disaster Recovery
ACME Bank operates two geographically separated data centres at least 250 miles apart, with Tier 0 systems replicated between them. Disaster recovery (DR) plans document failover and failback procedures for each tiered system.

### 4.5 Backups
Backups are performed daily (with continuous replication or transaction log shipping for Tier 0 databases), encrypted with AES-256, and stored in a separate location from production. At least one backup copy is immutable or logically air-gapped to protect against ransomware. Backup success is monitored daily and restoration is tested at least quarterly.

### 4.6 Testing and Exercises
Business continuity plans are exercised at least annually. Full DR failover tests for Tier 0 systems are performed at least annually, and results, including whether RTOs and RPOs were achieved, are reported to the Board Risk Committee. Identified gaps are tracked to remediation.

### 4.7 Crisis Management and Communications
A Crisis Management Plan defines activation criteria, the crisis management team, decision rights and communication protocols for staff, customers, regulators and media. Emergency mass-notification tools are tested at least semi-annually.

### 4.8 Pandemic and Workforce Resilience
ACME Bank maintains the capability for critical staff to work remotely and cross-trains staff for critical roles to avoid single points of dependency on individuals.

### 4.9 Third-Party Resilience
Critical third parties are required to maintain business continuity and disaster recovery plans, test them at least annually and provide evidence of testing to ACME Bank on request. Exit and contingency plans are maintained for critical third parties (see ACME-POL-007).

## 5. Exceptions
Exceptions to this policy must be requested through the GRC platform with a business justification, risk assessment and proposed compensating controls. Exceptions are approved by the policy owner and the CISO, are time-bound to a maximum of 12 months, and are recorded in the risk register.

## 6. Compliance and Enforcement
Compliance with this policy is monitored by the policy owner, Information Security and Internal Audit. Violations may result in disciplinary action in accordance with ACME-POL-015, up to and including termination of employment or contract.

## 7. Related Documents
ACME-POL-005, ACME-POL-007; FFIEC IT Handbook, Business Continuity Management booklet.
