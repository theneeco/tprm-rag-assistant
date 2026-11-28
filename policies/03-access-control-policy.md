---
policy_id: ACME-POL-003
title: Identity and Access Management Policy
organisation: ACME Bank
version: "3.4"
owner: Head of Identity and Access Management
approved_by: Information Security Steering Committee
effective_date: 2026-03-01
next_review: 2027-03-01
classification: Internal
---

# Identity and Access Management Policy

> ACME Bank is a fictional organisation. This document was written for a portfolio demonstration and is not legal or regulatory advice.

## 1. Purpose
This policy sets requirements for managing identities and controlling logical access to ACME Bank systems and data, so that access is granted on the principles of least privilege and need-to-know, and is promptly removed when no longer required.

## 2. Scope
Applies to all user, privileged, service and third-party accounts across ACME Bank applications, infrastructure, databases, network devices and cloud services.

## 3. Roles and Responsibilities
- **IAM Team:** operates identity lifecycle processes and the identity governance platform.
- **System Owners:** define roles, approve access and perform access reviews for their systems.
- **People Managers:** request and approve access for their reports and certify it during reviews.
- **Human Resources:** provides authoritative joiner, mover and leaver feeds.

## 4. Policy Statements
### 4.1 Least Privilege and Role-Based Access
Access is granted based on documented business need using role-based access control (RBAC). Users receive the minimum access necessary to perform their duties. Segregation of duties (SoD) rules are defined for critical financial systems and enforced by the identity governance platform.

### 4.2 Unique Identification
Every user is assigned a unique user ID. Shared or generic accounts are prohibited except for documented technical needs approved by the CISO, in which case use is attributable through a privileged access management (PAM) vault.

### 4.3 Joiner, Mover, Leaver Process
Access for new hires is provisioned only after an approved request and completed background check. On role change, access no longer required is removed within 5 business days. On termination, all logical access is disabled within 24 hours, and immediately for involuntary terminations. Leaver processing is driven automatically from the HR system.

### 4.4 Authentication and Password Requirements
Passwords must be at least 14 characters for standard users and 20 characters for privileged and service accounts, are checked against known-breached password lists, and are not subject to periodic forced rotation unless compromise is suspected, consistent with NIST SP 800-63B. Accounts lock after 5 consecutive failed attempts. Default vendor passwords must be changed before systems are placed into production.

### 4.5 Multi-Factor Authentication
Multi-factor authentication (MFA) is required for: all remote access; all privileged and administrative access; all access to cloud services and email; all access to the cardholder data environment; and all customer access to online and mobile banking. Phishing-resistant MFA (FIDO2/passkeys) is required for privileged administrators. SMS one-time passcodes are not permitted for workforce MFA.

### 4.6 Single Sign-On
Applications must integrate with the bank's central identity provider using SAML 2.0 or OpenID Connect wherever technically supported, so that authentication policy and deprovisioning are centrally enforced.

### 4.7 Privileged Access Management
Privileged accounts are separate from users' day-to-day accounts, stored in the PAM vault, issued on a just-in-time basis where supported, and all privileged sessions to production servers are recorded. Privileged access is limited to named individuals approved by the system owner and the CISO.

### 4.8 Service Accounts and Secrets
Service accounts are inventoried, assigned an owner, denied interactive login, and their credentials are stored in an approved secrets manager and rotated at least annually or upon personnel change. Hard-coding credentials in source code is prohibited and checked by automated secret scanning.

### 4.9 User Access Reviews
System owners review user access at least semi-annually for standard systems and quarterly for privileged access, SOX-relevant financial systems and the cardholder data environment. Inappropriate access identified in reviews is removed within 5 business days and review evidence is retained for audit.

### 4.10 Session Management
Inactive sessions are terminated or locked after 15 minutes for internal applications and 10 minutes for customer online banking.

### 4.11 Third-Party and Vendor Access
Third-party access is granted only under a contract, is time-bound with a maximum duration of 12 months before re-approval, uses named accounts with MFA, and vendor remote support sessions to production are brokered through the PAM solution and recorded.

## 5. Exceptions
Exceptions to this policy must be requested through the GRC platform with a business justification, risk assessment and proposed compensating controls. Exceptions are approved by the policy owner and the CISO, are time-bound to a maximum of 12 months, and are recorded in the risk register.

## 6. Compliance and Enforcement
Compliance with this policy is monitored by the policy owner, Information Security and Internal Audit. Violations may result in disciplinary action in accordance with ACME-POL-015, up to and including termination of employment or contract.

## 7. Related Documents
ACME-POL-001, ACME-POL-007, ACME-POL-013; NIST SP 800-63B.
