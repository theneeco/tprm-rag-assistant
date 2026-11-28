---
policy_id: ACME-POL-013
title: Security Logging and Monitoring Policy
organisation: ACME Bank
version: "2.5"
owner: Head of Security Operations
approved_by: Information Security Steering Committee
effective_date: 2026-03-01
next_review: 2027-03-01
classification: Internal
---

# Security Logging and Monitoring Policy

> ACME Bank is a fictional organisation. This document was written for a portfolio demonstration and is not legal or regulatory advice.

## 1. Purpose
This policy defines requirements for generating, protecting, retaining and reviewing security logs to detect and investigate security events and to support regulatory compliance.

## 2. Scope
Applies to all ACME Bank production systems, security devices, applications, databases, network infrastructure, identity systems and cloud services.

## 3. Roles and Responsibilities
- **Security Operations Centre (SOC):** monitors and investigates security events.
- **System Owners:** ensure their systems generate and forward required logs.
- **Security Engineering:** operates the security information and event management (SIEM) platform.

## 4. Policy Statements
### 4.1 Events to be Logged
Systems log, at a minimum: successful and failed authentication; privileged and administrative actions; account and permission changes; access to Restricted data; changes to security configurations; system start-up and shutdown; and security tool alerts. Log records include user ID, timestamp, event type, source and outcome.

### 4.2 Centralised Logging and SIEM
Security logs are forwarded in near real time to a centralised SIEM. Correlation rules and use cases are mapped to MITRE ATT&CK and reviewed at least semi-annually.

### 4.3 Monitoring and Review
The SOC monitors SIEM alerts 24x7x365. Critical alerts are triaged within 15 minutes. Logs of critical systems and the cardholder data environment are reviewed daily through automated alerting, as required by PCI DSS.

### 4.4 Log Protection
Logs are protected against unauthorised access, modification and deletion. Access to logs is restricted to authorised personnel, and administrators of a system cannot alter that system's logs in the SIEM. Log integrity is protected through write-once storage or integrity monitoring.

### 4.5 Log Retention
Security logs are retained for at least one year, with the most recent 90 days immediately available for analysis. Logs related to the cardholder data environment and SOX-relevant systems are retained in accordance with those requirements, and logs relating to security incidents are retained for the life of the incident record.

### 4.6 Time Synchronisation
All systems synchronise clocks to authoritative time sources using NTP so that log timestamps are consistent.

### 4.7 User Activity and Insider Threat Monitoring
User and entity behaviour analytics (UEBA) is used to detect anomalous activity indicative of compromised accounts or insider threats, in compliance with applicable employee privacy laws.

### 4.8 Threat Intelligence
ACME Bank is a member of FS-ISAC and consumes threat intelligence feeds that are integrated with the SIEM and used to inform detection and vulnerability prioritisation.

## 5. Exceptions
Exceptions to this policy must be requested through the GRC platform with a business justification, risk assessment and proposed compensating controls. Exceptions are approved by the policy owner and the CISO, are time-bound to a maximum of 12 months, and are recorded in the risk register.

## 6. Compliance and Enforcement
Compliance with this policy is monitored by the policy owner, Information Security and Internal Audit. Violations may result in disciplinary action in accordance with ACME-POL-015, up to and including termination of employment or contract.

## 7. Related Documents
ACME-POL-003, ACME-POL-005, ACME-POL-011.
