---
policy_id: ACME-POL-008
title: Data Classification and Handling Policy
organisation: ACME Bank
version: "2.2"
owner: Chief Data Officer
approved_by: Information Security Steering Committee
effective_date: 2026-03-01
next_review: 2027-03-01
classification: Internal
---

# Data Classification and Handling Policy

> ACME Bank is a fictional organisation. This document was written for a portfolio demonstration and is not legal or regulatory advice.

## 1. Purpose
This policy defines how ACME Bank classifies information according to its sensitivity and the handling controls required for each classification level.

## 2. Scope
Applies to all information created, received, stored or processed by or on behalf of ACME Bank, in any format (electronic, paper or verbal).

## 3. Roles and Responsibilities
- **Chief Data Officer:** owns the classification scheme.
- **Data Owners:** assign classification and approve access to their data.
- **Data Custodians (IT):** implement technical handling controls.
- **All users:** handle information according to its classification.

## 4. Policy Statements
### 4.1 Classification Levels
ACME Bank uses four classification levels: **Public** (approved for public release); **Internal** (general business information not intended for public release); **Confidential** (sensitive business information, employee data and customer NPI); and **Restricted** (the most sensitive data, including cardholder data, authentication credentials, social security numbers, account numbers with access codes, and material non-public information). Unclassified information is treated as Internal by default.

### 4.2 Labelling
Documents and emails classified as Confidential or Restricted are labelled using the bank's sensitivity labelling tool, which applies visual markings and protection automatically.

### 4.3 Handling Requirements
Confidential and Restricted data must be encrypted at rest and in transit (see ACME-POL-004), accessed only on a need-to-know basis, and stored only in approved bank systems. Restricted data must not be stored on endpoints or removable media and must not be sent by email except through approved encryption.

### 4.4 Data Loss Prevention
ACME Bank operates data loss prevention (DLP) controls on email, web, endpoints and cloud applications to detect and block unauthorised transmission of Confidential and Restricted data, including NPI and payment card numbers. DLP alerts are investigated by the security team.

### 4.5 Data Inventory and Mapping
Data owners maintain a data inventory identifying where Confidential and Restricted data is stored, processed and transmitted, including flows to third parties. The inventory is reviewed at least annually.

### 4.6 Non-Production Use
Confidential or Restricted production data may not be copied into development or test environments unless it is masked, tokenised or synthetic, or an exception is approved by the data owner and CISO.

### 4.7 Sharing with Third Parties
Confidential and Restricted data may only be shared with third parties that have completed due diligence under ACME-POL-007 and are bound by a contract containing confidentiality and data protection terms.

## 5. Exceptions
Exceptions to this policy must be requested through the GRC platform with a business justification, risk assessment and proposed compensating controls. Exceptions are approved by the policy owner and the CISO, are time-bound to a maximum of 12 months, and are recorded in the risk register.

## 6. Compliance and Enforcement
Compliance with this policy is monitored by the policy owner, Information Security and Internal Audit. Violations may result in disciplinary action in accordance with ACME-POL-015, up to and including termination of employment or contract.

## 7. Related Documents
ACME-POL-004, ACME-POL-009, ACME-POL-010.
