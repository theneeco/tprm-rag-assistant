---
policy_id: ACME-POL-001
title: Information Security Policy
organisation: ACME Bank
version: "4.1"
owner: Chief Information Security Officer (CISO)
approved_by: Board Risk Committee
effective_date: 2026-03-01
next_review: 2027-03-01
classification: Internal
---

# Information Security Policy

> ACME Bank is a fictional organisation. This document was written for a portfolio demonstration and is not legal or regulatory advice.

## 1. Purpose
This policy establishes ACME Bank's Information Security Program (ISP) and sets the overarching requirements for protecting the confidentiality, integrity and availability of customer and bank information. It is the parent policy for all subordinate information security and IT policies.

## 2. Scope
Applies to all ACME Bank entities, employees, contractors, consultants, temporary staff and third parties that access ACME Bank information or information systems, in all locations and environments including on-premises, cloud and remote work.

## 3. Roles and Responsibilities
- **Board of Directors / Board Risk Committee:** approves this policy annually and receives a written information security report from the CISO at least annually, as required by the GLBA Safeguards Rule and NYDFS 23 NYCRR 500.
- **CISO:** owns the Information Security Program, maintains this policy suite and reports security risk to executive management and the Board.
- **Information Security Steering Committee (ISSC):** chaired by the CISO with the CIO, CRO, Chief Privacy Officer and Head of Internal Audit; meets quarterly to oversee security risk and approve standards.
- **System and Data Owners:** accountable for applying controls to the assets they own.
- **All workforce members:** responsible for complying with this policy and reporting suspected security incidents.

## 4. Policy Statements
### 4.1 Information Security Program
ACME Bank maintains a documented, risk-based Information Security Program aligned to the NIST Cybersecurity Framework (CSF) 2.0 and ISO/IEC 27001:2022, and designed to meet the requirements of the Gramm-Leach-Bliley Act (GLBA) Safeguards Rule, FFIEC IT Examination Handbook guidance, NYDFS 23 NYCRR 500 and PCI DSS v4.0 for cardholder data environments.

### 4.2 Policy Framework and Review
The information security policy suite consists of this policy and fourteen subordinate policies. All policies are reviewed at least annually, or upon significant change in the threat landscape, regulation or business, and approved by the ISSC (subordinate policies) or the Board Risk Committee (this policy). Policies are published on the bank intranet and acknowledged by all workforce members at hire and annually thereafter.

### 4.3 Risk Assessment
A formal information security risk assessment is performed at least annually and whenever there is a material change to systems or business processes. Risks are rated using the enterprise risk methodology (likelihood x impact), recorded in the GRC risk register, assigned an owner and treated (mitigate, transfer, avoid or accept). Risk acceptances above "Medium" require CISO and business executive sign-off and are re-reviewed at least annually.

### 4.4 Security Organisation
ACME Bank employs a dedicated information security function independent of IT operations. The CISO reports to the Chief Risk Officer with a direct line to the Board Risk Committee. Security responsibilities are segregated so that no single individual can both make and approve security-relevant changes.

### 4.5 Asset Management
All information assets (hardware, software, cloud services and data stores) are recorded in a centrally maintained asset inventory with an assigned owner and data classification. The inventory is reconciled at least quarterly. Unauthorised assets discovered on the network are quarantined.

### 4.6 Independent Assurance
The Information Security Program is independently assessed annually by Internal Audit and periodically by external auditors. ACME Bank undergoes an annual SOC 2 Type II examination covering the Security, Availability and Confidentiality trust services criteria for its digital banking platform, and an annual PCI DSS assessment by a Qualified Security Assessor (QSA). Independent penetration tests are performed at least annually (see ACME-POL-012).

### 4.7 Secure Configuration
Systems are deployed using hardened baseline configurations derived from CIS Benchmarks. Deviations from baselines are documented and approved through change management. Configuration compliance is monitored continuously and drift is remediated within 30 days.

### 4.8 Endpoint and Malware Protection
All servers and endpoints run centrally managed endpoint detection and response (EDR) software with real-time protection. Signatures and agents are updated automatically. Removable media is blocked by default on bank endpoints; exceptions require a business justification and ISSC approval. Bank laptops use full-disk encryption (see ACME-POL-004).

### 4.9 Network Security
The bank network is segmented into security zones (internet DMZ, corporate, production, cardholder data environment and management). Traffic between zones is restricted by next-generation firewalls on a deny-by-default basis. Firewall rule sets are reviewed at least every six months. Remote access to the bank network requires VPN or zero-trust network access with multi-factor authentication.

### 4.10 Secure Software Development
Software developed by or for ACME Bank follows a secure software development lifecycle (SSDLC) including threat modelling for significant changes, peer code review, static application security testing (SAST), software composition analysis (SCA) for open-source dependencies, and dynamic testing (DAST) prior to production release. Developers complete secure coding training annually. Production data is not used in non-production environments unless masked or anonymised.

### 4.11 Cloud Security
Use of cloud services requires a security and third-party risk assessment before onboarding. Cloud environments are governed by a cloud security baseline, monitored by a cloud security posture management (CSPM) tool, and administered only through MFA-protected, federated identities.

### 4.12 Security Metrics and Reporting
The CISO reports key risk indicators (KRIs) monthly to executive management and quarterly to the Board Risk Committee, including patch compliance, open high-risk findings, incident trends, phishing simulation results and third-party risk status.

## 5. Exceptions
Exceptions to this policy must be requested through the GRC platform with a business justification, risk assessment and proposed compensating controls. Exceptions are approved by the policy owner and the CISO, are time-bound to a maximum of 12 months, and are recorded in the risk register.

## 6. Compliance and Enforcement
Compliance with this policy is monitored by the policy owner, Information Security and Internal Audit. Violations may result in disciplinary action in accordance with ACME-POL-015, up to and including termination of employment or contract.

## 7. Related Documents
ACME-POL-002 through ACME-POL-015; Enterprise Risk Management Framework.
