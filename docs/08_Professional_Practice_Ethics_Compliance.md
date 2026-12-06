# Professional Practice, Ethics and Compliance

| Item | Detail |
|---|---|
| Project | Secure Student Support Case Management System (SSCMS) |
| Author | Prashanth Nenavath (Student ID 2612301) |
| SSDLC stages | Requirements to Evaluation (cross-cutting) |
| Document ID | SSCMS-DOC-08 |
| Version | 1.0 |

This document addresses core requirement 4 of the scenario (professional practice, ethics and compliance). It explains the ethical responsibilities that come with handling students' support requests, the legal framework, how confidentiality, transparency, accountability and auditability are built into the system, and which industry frameworks guided the work. The legal points are the developer's reading of the law and guidance; the university's Data Protection Officer (DPO) must confirm them before the system is used with real data.

## 1. Ethical responsibilities

Students usually contact a support service when they are under pressure: struggling with mental health, a disability, debt or housing problems. The people whose data is in this system are therefore often vulnerable, and the power is unequal: the university holds information that could affect how a student is seen and treated. This creates several ethical duties for the developer.

| Duty | Why it matters here | How the system meets it |
|---|---|---|
| Do no harm | A leaked wellbeing disclosure could cause distress, stigma or discrimination | Encryption of all free text, role and object-level access control, tested as attacks (TC-S-18 to TC-S-21) |
| Respect confidentiality | Students share private details expecting only their adviser to read them | Staff see only assigned cases; internal notes are never shown to students; every view is audited |
| Be honest | Students and the university must be able to trust what the system claims | Real test results only; residual risks stated openly in the Evaluation Report (BCS clause 3e) |
| Fairness and inclusion | Support must be open to every student | Names in any script accepted (defect DEF-01 was found and fixed), accessible and phone-friendly interface, no CAPTCHA that blocks assistive technology, MFA optional for students who may not own a smartphone |
| Minimise data | Collecting less means less to lose | No date of birth, address or phone number; only what the service needs (ER-03) |
| Use only synthetic data | Real student data must never be used to build or demonstrate software | All seed and test data is invented (for example "Asha Verma", student ID 2400101, domain `example.ac.uk`) |
| Respect staff | Caseworkers also have privacy and need to work without fear of false blame | Audit entries record actions, not opinions; staff accounts are deactivated rather than deleted so history stays fair and accurate |

The BCS Code of Conduct requires members to "have due regard for public health, privacy, security and wellbeing of others" (BCS, 2022, p. 2, clause 1a). In this project that clause is the reason why privacy controls were treated as core features rather than optional extras.

## 2. Legal and regulatory framework

### 2.1 UK GDPR and the Data Protection Act 2018

The UK GDPR (as amended by the Data (Use and Access) Act 2025) and the Data Protection Act 2018 apply because the system processes personal data about identifiable students and staff. One recent change is worth noting: from 30 September 2026 the legislation refers to the regulator as "the Commission", although its website is still branded as the ICO.

**Special category data.** Wellbeing and disability requests contain "data concerning health", which covers physical or mental health (UK GDPR, art. 4(15)). Processing it is prohibited unless an Article 9(2) condition applies in addition to an Article 6 lawful basis (UK GDPR, art. 9(1) and 9(2); ICO, 2026a, "What is the combined effect of these rules?"). The ICO also makes clear that financial information, although sensitive, is not special category data (ICO, 2026a, "Why is this data special?"). The system therefore classifies financial requests as Confidential and health or disability requests as Highly Confidential, but encrypts all free text in the same way, because a student may mention health in any category.

**Possible lawful conditions (for the DPO to confirm).** The general support service is likely to rely on the university's public task (Article 6(1)(e)). For health data, Article 9(2)(g) substantial public interest is likely to apply through the Data Protection Act 2018, which links this condition to Schedule 1, Part 2 (Data Protection Act 2018, s. 10(3)). Relevant conditions include paragraph 17, "Counselling etc", for confidential counselling, advice and support, and paragraph 18, "Safeguarding of children and of individuals at risk" (Data Protection Act 2018, sch. 1, pt. 2, paras. 17 and 18). Paragraph 16, "Support for individuals with a particular disability or medical condition", is limited to not-for-profit membership bodies, so it is unlikely to fit a university, and the privacy notice was corrected not to rely on it. These Part 2 conditions require an "appropriate policy document" setting out how the principles are followed and how long data is kept (Data Protection Act 2018, sch. 1, pt. 2, para. 5; sch. 1, pt. 4, para. 39). Explicit consent (Article 9(2)(a)) may be unsuitable for a public body because of the power imbalance (ICO, 2026a, "How do the conditions work?").

**Data protection impact assessment (DPIA).** Large-scale processing of special category data, or processing that decides access to a service, needs a DPIA, and the ICO advises carrying one out whenever there is doubt (ICO, 2026a, "Do we need to do a DPIA?"). The Requirements Specification, the STRIDE model and this document give most of the content a DPIA needs; the university should complete its formal DPIA before go-live.

### 2.2 How the UK GDPR principles are built into the system

| Principle (UK GDPR, art. 5) | Implementation |
|---|---|
| Lawfulness, fairness and transparency, 5(1)(a) | Privacy notice page; acknowledgement at registration and on every new request |
| Purpose limitation, 5(1)(b) | Data used only for support; no analytics or marketing; reports show counts only |
| Data minimisation, 5(1)(c): "adequate, relevant and limited to what is necessary" | Only name, student ID, course and university email are collected; audit entries hold no case text |
| Accuracy, 5(1)(d) | Students can see their details; the privacy notice explains how to correct them |
| Storage limitation, 5(1)(e) | Closed cases are archived and deleted 6 years later with `purge-archived` (ER-04) |
| Integrity and confidentiality, 5(1)(f) | Encryption, access control, HTTPS, append-only audit log, backups |
| Accountability, 5(2) | Tamper-evident audit log, documented design decisions, test evidence |

### 2.3 Other articles

| Article | Requirement | Implementation |
|---|---|---|
| Art. 15 Right of access | A copy of the person's data; the copy must not adversely affect the rights of others (art. 15(4)) | "Download my data" gives each student their account, requests and messages as JSON. Internal staff notes are left out and handled by the DPO, who can apply exemptions such as information about other people (ICO, 2026b, "What exemptions are relevant for SARs?"). The audit log helps answer requests within the one-month limit. |
| Art. 25 Data protection by design and by default | Measures built in from the start; by default only necessary data and limited access | Security requirements were written before any code; staff see only assigned cases by default; the ICO describes this as thinking about data protection and privacy at the start of every activity (ICO, 2026c, "At a glance") |
| Art. 32 Security of processing | Appropriate measures, including "the pseudonymisation and encryption of personal data" (art. 32(1)(a)), resilience, restore and regular testing | Field encryption, rotating keys, backups and restore tests, 209 automated tests and scans in CI |
| Art. 33 Breach notification | Notify the regulator within 72 hours where there is a risk; document every breach (art. 33(1) and 33(5)) | The audit log shows who accessed which case and when, which helps judge the scope of a breach quickly; the Deployment Guide's monitoring steps help detect one |

### 2.4 Confidentiality beyond the law

Even where the law would allow it, the service should not share a student's disclosure more widely than needed. The system supports this: staff cannot browse other caseworkers' cases, administrators do not write case notes, and the student is told in the privacy notice exactly who can read their request.

## 3. Transparency, accountability and auditability

- **Transparency.** The privacy notice explains in plain language what is collected, why, who sees it, how long it is kept and how to complain. Students can see who is assigned to their case and the status history.
- **Accountability.** Every important action is recorded with who did it, when, from which address and with what outcome. Administrators cannot change their own role or remove the last administrator, and every privilege change is audited.
- **Auditability.** The audit log is append-only and protected by an HMAC hash chain, so editing or deleting evidence is detectable (TC-S-15, TC-S-16). Viewing and verifying the audit log is itself audited.

These features answer the scenario's complaint of "poor auditing" and give the university evidence to show compliance, as Article 5(2) requires.

## 4. Industry frameworks and best practice

| Framework | How it was applied |
|---|---|
| OWASP Top 10:2025 (OWASP Foundation, 2025) | Each category mapped to controls and tests (Evaluation Report, 4.1) |
| OWASP ASVS 5.0.0 (OWASP Foundation, 2025i) | Used as a checklist; Level 1 met for the areas checked and most of Level 2; gaps listed honestly |
| OWASP Cheat Sheet Series | Password storage, session management, CSRF, authentication, authorisation, logging and CSP guidance followed and cited in the design and evaluation |
| Microsoft STRIDE (Microsoft, 2022) | Threat categories applied to every DFD element and data flow (Design Document, section 7) |
| NIST SP 800-218 SSDF (Souppaya, Scarfone and Dodson, 2022) | PO: security requirements defined first; PS: code in Git with branches; PW: threat modelling (PW.1), reuse of vetted libraries (PW.4), secure coding (PW.5), static analysis (PW.7) and testing (PW.8); RV: dependency scanning and a maintenance plan |
| NIST SP 800-63B-4 (Temoshok et al., 2025) | Password rules (length, block list, no composition rules, no forced expiry), TOTP replay protection, rate limiting, session timeouts |
| NCSC password guidance and secure development principles (NCSC, 2018a; 2018b) | MFA for privileged accounts, lockout between 5 and 10 attempts, no complexity rules; the principle that complex code is harder to secure guided the modular design; continuous security testing in CI |
| ICO guidance (ICO, 2026a; 2026b; 2026c; n.d.b) | Special category data, subject access, data protection by design, encryption key management |
| BCS Code of Conduct (BCS, 2022) | Professional duties summarised in section 5 |

Academic work supports the same approach. Sindala and Hasan (2025, pp. 5 to 6) apply DFDs and STRIDE to a web application holding sensitive health-related research data and reach a similar set of mitigations: strong authentication and MFA against spoofing, integrity checks against tampering, logging and auditing of user actions against repudiation (p. 5), and encryption with restricted access against information disclosure.

## 5. Professional conduct during the project

| BCS clause (BCS, 2022, pp. 2 to 3) | Practice in this project |
|---|---|
| 1a Privacy, security and wellbeing of others | Privacy controls treated as core features; synthetic data only |
| 1c, 1d No discrimination; equal access | Inclusive name validation, accessible and responsive interface |
| 2a, 2b Work within competence | Module-taught methods used first; established libraries used instead of home-made cryptography |
| 2c Keep skills current | Current editions of OWASP Top 10, ASVS and NIST SP 800-63B used; outdated choices (bcrypt, Fernet's AES-128-CBC) named with a migration plan |
| 2d Comply with legislation | UK GDPR and DPA 2018 analysed and mapped to features |
| 2e Accept honest criticism | Automated tests, Bandit and pip-audit act as independent checks; all defects recorded |
| 3d Do not disclose confidential information | Secrets never committed (`.env` ignored from the first commit); logs exclude personal case details |
| 3e Do not misrepresent performance | Only real test results reported; limitations and partial standards compliance stated plainly |

Professional development practice was also followed: a clear branching strategy (`main`, `develop`, `feature/*`), small commits with descriptive messages linked to issues, a CI pipeline, documentation kept with the code, and an honest statement of how AI assistance was used (`docs/09_AI_Use_Statement.md`).

## 6. Responsible design decisions with ethical weight

- **Staff notes are hidden from students but not secret from the law.** Hiding notes protects staff candour and third parties, but students still have a right of access, so requests for notes are routed to the DPO rather than refused by the software.
- **MFA is optional for students.** Making it compulsory would add security but could stop some students seeking help at a difficult moment. The choice favours access to support and is recorded as a residual risk.
- **No automated decisions.** The system never decides on support by itself; every decision is made by a person, which avoids unfair automated profiling.
- **Retention is limited.** Sensitive records are not kept forever; archived cases are deleted after six years.

## References

BCS, The Chartered Institute for IT (2022) *Code of Conduct for BCS Members*. Version 8. Swindon: BCS. Available at: https://www.bcs.org/media/2211/bcs-code-of-conduct.pdf (Accessed: 6 December 2026).

Data Protection Act 2018, c. 12. Available at: https://www.legislation.gov.uk/ukpga/2018/12/contents (Accessed: 6 December 2026).

Information Commissioner's Office (ICO) (2026a) *Special category data*. Available at: https://ico.org.uk/for-organisations/uk-gdpr-guidance-and-resources/lawful-basis/special-category-data/ (Accessed: 6 December 2026).

Information Commissioner's Office (ICO) (2026b) *A guide to subject access*. Available at: https://ico.org.uk/for-organisations/uk-gdpr-guidance-and-resources/subject-access-requests/a-guide-to-subject-access/ (Accessed: 6 December 2026).

Information Commissioner's Office (ICO) (2026c) *Data protection by design and by default*. Available at: https://ico.org.uk/for-organisations/uk-gdpr-guidance-and-resources/accountability-and-governance/guide-to-accountability-and-governance/data-protection-by-design-and-by-default/ (Accessed: 6 December 2026).

Information Commissioner's Office (ICO) (n.d.b) *Encryption*. Available at: https://ico.org.uk/for-organisations/uk-gdpr-guidance-and-resources/security/a-guide-to-data-security/encryption/ (Accessed: 6 December 2026).

Microsoft (2022) *Microsoft Threat Modeling Tool threats*. Microsoft Learn. Available at: https://learn.microsoft.com/en-us/azure/security/develop/threat-modeling-tool-threats (Accessed: 6 December 2026).

National Cyber Security Centre (NCSC) (2018a) *Password policy: updating your approach*. Available at: https://www.ncsc.gov.uk/collection/passwords/updating-your-approach (Accessed: 6 December 2026).

National Cyber Security Centre (NCSC) (2018b) *Secure development and deployment guidance*. Available at: https://www.ncsc.gov.uk/collection/developers-collection (Accessed: 6 December 2026).

OWASP Foundation (2025) *OWASP Top 10:2025*. Available at: https://top10.owasp.org/2025/ (Accessed: 6 December 2026).

OWASP Foundation (2025i) *OWASP Application Security Verification Standard 5.0.0*. Available at: https://github.com/OWASP/ASVS/tree/v5.0.0/5.0/en (Accessed: 6 December 2026).

Regulation (EU) 2016/679 of the European Parliament and of the Council of 27 April 2016 on the protection of natural persons with regard to the processing of personal data and on the free movement of such data (United Kingdom General Data Protection Regulation). Available at: https://www.legislation.gov.uk/eur/2016/679/contents (Accessed: 6 December 2026).

Sindala, B.M. and Hasan, R. (2025) 'Security analysis and threat modeling of research management applications [Extended version]', *arXiv preprint* arXiv:2510.03407. Extended version of a paper in SoutheastCon 2025, Concord, NC, USA, pp. 782-787. Available at: https://arxiv.org/abs/2510.03407 (Accessed: 6 December 2026).

Souppaya, M., Scarfone, K. and Dodson, D. (2022) *Secure Software Development Framework (SSDF) Version 1.1: Recommendations for Mitigating the Risk of Software Vulnerabilities*. NIST Special Publication 800-218. Gaithersburg, MD: National Institute of Standards and Technology. Available at: https://doi.org/10.6028/NIST.SP.800-218 (Accessed: 6 December 2026).

Temoshok, D., Fenton, J., Choong, Y.-Y., Lefkovitz, N., Regenscheid, A., Galluzzo, R. and Richer, J. (2025) *Digital Identity Guidelines: Authentication and Authenticator Management*. NIST Special Publication 800-63B-4. Gaithersburg, MD: National Institute of Standards and Technology. Available at: https://pages.nist.gov/800-63-4/sp800-63b.html (Accessed: 6 December 2026).
