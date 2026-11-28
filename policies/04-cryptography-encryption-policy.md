---
policy_id: ACME-POL-004
title: Cryptography and Encryption Policy
organisation: ACME Bank
version: "2.3"
owner: CISO
approved_by: Information Security Steering Committee
effective_date: 2026-03-01
next_review: 2027-03-01
classification: Internal
---

# Cryptography and Encryption Policy

> ACME Bank is a fictional organisation. This document was written for a portfolio demonstration and is not legal or regulatory advice.

## 1. Purpose
This policy defines the requirements for the use of cryptography to protect ACME Bank information at rest and in transit, and for the secure management of cryptographic keys and certificates.

## 2. Scope
Applies to all ACME Bank systems, applications, endpoints, removable media, backups and cloud services that store, process or transmit bank information, and to third parties processing ACME Bank data.

## 3. Roles and Responsibilities
- **CISO:** approves cryptographic standards and algorithms.
- **Cryptographic Services Team:** operates the key management system, hardware security modules (HSMs) and public key infrastructure (PKI).
- **System Owners:** ensure their systems implement required encryption.

## 4. Policy Statements
### 4.1 Approved Algorithms
Only industry-standard, publicly vetted algorithms approved by the CISO may be used: AES with 256-bit keys for symmetric encryption; RSA with keys of at least 3072 bits or ECC P-256 or stronger for asymmetric encryption and signatures; SHA-256 or stronger for hashing. Deprecated algorithms (DES, 3DES, RC4, MD5, SHA-1) are prohibited. Cryptographic modules protecting Restricted data must be FIPS 140-2 or FIPS 140-3 validated.

### 4.2 Encryption at Rest
All Confidential and Restricted data, including customer NPI and cardholder data, is encrypted at rest using AES-256. This includes databases, file storage, cloud object storage, backups and backup media. Laptops and desktops use full-disk encryption, and mobile devices accessing bank data must be encrypted.

### 4.3 Encryption in Transit
All data transmitted over public or untrusted networks is encrypted using TLS 1.2 or higher, with TLS 1.3 preferred. SSL and TLS 1.0/1.1 are disabled. Internal transmission of Restricted data, including cardholder data and authentication credentials, is also encrypted. Approved secure file transfer (SFTP or HTTPS-based managed file transfer) is used for bulk data exchange with third parties.

### 4.4 Password and Credential Storage
Passwords are never stored in plain text or with reversible encryption; they are hashed using an adaptive algorithm (bcrypt, scrypt, PBKDF2 or Argon2) with a unique salt.

### 4.5 Key Management
Cryptographic keys are generated, stored and managed in HSMs or a cloud key management service backed by FIPS-validated HSMs. Key management follows NIST SP 800-57, including documented key generation, distribution, storage, rotation, revocation and destruction. Data encryption keys are rotated at least annually; master keys are protected under dual control and split knowledge. Keys are never stored alongside the data they protect.

### 4.6 Certificate Management
Digital certificates are issued by the bank's internal PKI or approved public certificate authorities, tracked in a certificate inventory, and renewed before expiry. Wildcard certificates for public-facing services require CISO approval.

### 4.7 Tokenisation and Payment Data
Primary account numbers (PANs) are rendered unreadable wherever stored using tokenisation or strong encryption, as required by PCI DSS v4.0 Requirement 3. Sensitive authentication data (full track data, CVV2, PIN blocks) is never stored after authorisation.

### 4.8 Customer-Managed Keys and Third Parties
Third parties hosting ACME Bank Restricted data must encrypt it at rest and in transit to the standards in this policy. For critical cloud services ACME Bank uses customer-managed keys where supported.

## 5. Exceptions
Exceptions to this policy must be requested through the GRC platform with a business justification, risk assessment and proposed compensating controls. Exceptions are approved by the policy owner and the CISO, are time-bound to a maximum of 12 months, and are recorded in the risk register.

## 6. Compliance and Enforcement
Compliance with this policy is monitored by the policy owner, Information Security and Internal Audit. Violations may result in disciplinary action in accordance with ACME-POL-015, up to and including termination of employment or contract.

## 7. Related Documents
ACME-POL-001, ACME-POL-008; NIST SP 800-57; PCI DSS v4.0.
