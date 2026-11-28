---
policy_id: ACME-POL-005
title: Security Incident Response Policy
organisation: ACME Bank
version: "3.2"
owner: Head of Security Operations
approved_by: Information Security Steering Committee
effective_date: 2026-03-01
next_review: 2027-03-01
classification: Internal
---

# Security Incident Response Policy

> ACME Bank is a fictional organisation. This document was written for a portfolio demonstration and is not legal or regulatory advice.

## 1. Purpose
This policy establishes how ACME Bank prepares for, detects, responds to and recovers from information security incidents, including incidents involving customer data, and meets its regulatory and contractual notification obligations.

## 2. Scope
Applies to all security events and incidents affecting ACME Bank systems, data or services, including incidents occurring at third parties that process ACME Bank data.

## 3. Roles and Responsibilities
- **Computer Security Incident Response Team (CSIRT):** led by the Head of Security Operations; triages, investigates, contains and coordinates response.
- **Incident Commander:** designated per major incident to lead response and decision-making.
- **Chief Privacy Officer and Legal:** assess breach notification obligations.
- **Corporate Communications:** manages external and customer communications.
- **All workforce members:** report suspected incidents immediately.

## 4. Policy Statements
### 4.1 Incident Response Plan
ACME Bank maintains a documented Incident Response Plan (IRP) with playbooks for common scenarios including ransomware, phishing and account compromise, data breach, insider threat, DDoS and third-party compromise. The IRP follows the NIST SP 800-61 lifecycle: preparation; detection and analysis; containment, eradication and recovery; and post-incident activity. The IRP is reviewed and updated at least annually.

### 4.2 Detection and 24x7 Monitoring
Security events are monitored 24 hours a day, 7 days a week, 365 days a year by the Security Operations Centre (SOC), supported by a managed detection and response (MDR) provider. Alerts are triaged according to documented severity criteria.

### 4.3 Reporting Incidents
Workforce members must report suspected security incidents immediately, and in any case within one hour of discovery, to the IT Service Desk or the security hotline. Third parties must notify ACME Bank of security incidents affecting ACME Bank data without undue delay and in no case later than 24 hours after discovery, as required by contract.

### 4.4 Severity Classification
Incidents are classified as Severity 1 (Critical), 2 (High), 3 (Medium) or 4 (Low) based on impact to customers, data, operations and regulatory exposure. Severity 1 and 2 incidents trigger escalation to the CISO and executive management within one hour, and the Board Risk Committee is informed of Severity 1 incidents.

### 4.5 Containment, Evidence and Forensics
Containment actions are prioritised to limit harm. Evidence is collected and preserved with chain-of-custody documentation. ACME Bank maintains a retainer with an external digital forensics and incident response (DFIR) firm and cyber insurance coverage.

### 4.6 Regulatory and Customer Notification
The Chief Privacy Officer and Legal determine notification obligations. ACME Bank notifies its primary federal regulator of notification incidents as soon as possible and no later than 36 hours after determination, per the federal Computer-Security Incident Notification Rule; notifies NYDFS within 72 hours of determining a reportable cybersecurity event; and notifies affected customers, state authorities and card brands as required by applicable law and contracts. Where ACME Bank acts as a service provider, it notifies affected clients without undue delay.

### 4.7 Testing and Training
The IRP is tested at least annually through tabletop exercises involving executive management, and technical response capabilities are tested through simulations or red-team exercises. CSIRT members receive role-specific incident response training annually.

### 4.8 Post-Incident Review
A post-incident review (lessons learned) is completed within 30 days of closing every Severity 1 or 2 incident. Root causes and corrective actions are tracked to closure in the GRC platform.

### 4.9 Incident Records
All incidents are recorded in the incident management system with timeline, actions, impact and resolution. Incident records are retained for at least seven years.

## 5. Exceptions
Exceptions to this policy must be requested through the GRC platform with a business justification, risk assessment and proposed compensating controls. Exceptions are approved by the policy owner and the CISO, are time-bound to a maximum of 12 months, and are recorded in the risk register.

## 6. Compliance and Enforcement
Compliance with this policy is monitored by the policy owner, Information Security and Internal Audit. Violations may result in disciplinary action in accordance with ACME-POL-015, up to and including termination of employment or contract.

## 7. Related Documents
ACME-POL-006, ACME-POL-007, ACME-POL-010, ACME-POL-013; NIST SP 800-61.
