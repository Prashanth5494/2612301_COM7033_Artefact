# Requirements Specification

| Item | Detail |
|---|---|
| Project | Secure Student Support Case Management System (SSCMS) |
| Module | COM7033 Secure Software Development, Assessment 1 |
| Author | Prashanth Nenavath (Student ID 2612301) |
| SSDLC stage | Requirements Analysis |
| Document ID | SSCMS-DOC-01 |
| Version | 1.0 |

## 1. Purpose and scope

This document records what the Student Support Case Management System must do and how it must protect the data it handles. It is the first product of the Secure Software Development Lifecycle (SSDLC) for the project. Every later document (plan, design, tests, evaluation) refers back to the identifiers used here (BR, FR, SR, ER, T and TC numbers), so that each security control can be traced to a real business need and a real threat.

The scope is a web application built with Python and Flask, with data held in SQLite databases. It covers student registration and login, submission and tracking of support requests, case handling by support staff, administration of users and cases, and a tamper-evident audit log. Email notifications, integration with the university student record system and single sign-on are out of scope for this version and are listed as future improvements in the Evaluation Report.

## 2. Scenario analysis

A university Student Support Service handles requests about wellbeing, academic support, financial concerns, disability support and accommodation. At present the service uses email and spreadsheets. The scenario names three problems with this approach, and each one shapes the requirements:

| Problem in the current process | What goes wrong in practice | What the new system must provide |
|---|---|---|
| Security concerns | Emails and spreadsheets can be forwarded, copied to personal devices or sent to the wrong person. Sensitive health and financial details sit in plain text in many places. | One controlled system, strong login, role-based access, encryption of sensitive fields at rest, HTTPS in transit. |
| Poor auditing | Nobody can reliably say who opened a student's disclosure, who changed a case or when. | An audit log of every important action (who, what, when, outcome) that cannot be quietly edited. |
| Inconsistent case management | Cases are tracked differently by different staff, statuses are not standard, and requests can be lost. | A single case record per request, a fixed status workflow (New, In Progress, Awaiting Student, Closed), assignment to a named staff member, and case history. |

The data in the scenario is highly sensitive. Wellbeing and disability requests often contain information about a student's physical or mental health, which is **special category data**: "data concerning health" covers both physical and mental health (UK GDPR, art. 4(15) and art. 9(1); ICO, 2026a, "What is special category data?"). Financial concerns and accommodation problems can reveal hardship or personal circumstances. A breach would harm students directly (distress, discrimination, loss of trust) and would expose the university to regulatory action. For this reason security is treated as a core requirement from the start, not as an extra.

## 3. Stakeholders and roles

### 3.1 Stakeholders

| Stakeholder | Interest in the system | How they are involved |
|---|---|---|
| Students | Ask for help easily, see progress, trust that their disclosures stay private | Primary users (role `student`) |
| Support staff (caseworkers) | Clear queue of assigned cases, record notes, update status, communicate with students | Primary users (role `staff`) |
| Administrators (service manager and system administrator) | Oversight of the service, manage users and assignments, archive records, investigate incidents | Primary users (role `admin`) |
| Data Protection Officer (DPO) | Lawful processing, subject access requests, breach handling | Consulted on retention, privacy notice and audit needs |
| University IT Security team | Secure hosting, patching, monitoring, incident response | Receives the Deployment Guide and security configuration |
| Senior management | Reduce risk and complaints, measure service demand | Uses dashboard figures through administrators |
| Information Commissioner's Office (ICO) | Regulator for UK GDPR and the Data Protection Act 2018 | External; the system must make compliance demonstrable |

### 3.2 Roles chosen and justification

Three application roles are used. This follows the least privilege and separation of duties principles taught in the module (Week 4).

| Role | Who | Justification |
|---|---|---|
| `student` | Any registered student | Can only create and read their own cases. Self-registration is allowed only for this role, because students are the large, open user group. |
| `staff` | Support caseworkers | Need full case detail, including internal notes, but only for cases assigned to them. They cannot assign cases, archive records or manage users, so one compromised staff account cannot see the whole caseload. |
| `admin` | Service manager or system administrator | Need oversight of all cases, user management, assignment, archiving and the audit log. Admins do not do day-to-day casework (they cannot change case status or write notes), which keeps the duties of oversight and casework apart. |

A separate "manager" role was considered and rejected for this version. Its duties (oversight, assignment, reports) overlap almost completely with the admin role, and an extra role would add complexity without a clear security benefit. A read-only "auditor" role is listed as a future improvement.

## 4. Business requirements

The business requirements describe what the system must do to support the service's workflows and objectives (Scenario, core requirement 1).

| ID | Business requirement | Scenario source |
|---|---|---|
| BR-01 | Students can register and apply for support online by choosing a support category and describing their need, instead of sending emails. | Description; "how users interact with records to apply for support" |
| BR-02 | Students can monitor their own requests: status, submission date, last update, assigned support and staff updates. | "how users ... monitor ... support" |
| BR-03 | Students can respond to a case when staff ask for more information (status Awaiting Student). | Case Status attribute |
| BR-04 | Students never see other students' data or internal staff notes. | Internal Staff Notes attribute; data sensitivity |
| BR-05 | Support staff have one consistent queue showing the cases assigned to them. | "inconsistent case management"; Assigned Support |
| BR-06 | Staff move cases through a single, defined status workflow. | Case Status attribute; inconsistent case management |
| BR-07 | Staff record internal notes and student-facing updates, and every case keeps a history of changes. | Internal Staff Notes; Last Updated Date |
| BR-08 | Administrators manage user accounts and roles (create staff accounts, change roles, deactivate, unlock). | "how administrators manage ... users" |
| BR-09 | Administrators assign and reassign cases to staff members. | Assigned Support attribute |
| BR-10 | Administrators can view all cases and service-level figures for oversight. | "system oversight" |
| BR-11 | Administrators archive closed cases so they leave the active workload but are kept for the retention period. | "operations ... archive" |
| BR-12 | Administrators review the audit log and check that it has not been altered. | "audit and accountability needs" |
| BR-13 | Every important action is recorded with who did it, what was done, when, and the result. | "poor auditing" |
| BR-14 | The service stays available and data stays correct during normal use (no lost or half-saved updates). | Availability; integrity |
| BR-15 | The university can show compliance with the UK GDPR and the Data Protection Act 2018. | Scenario section 4 |

### 4.1 Data operations (create, view, update, archive)

| Entity | Create | View | Update | Archive or delete |
|---|---|---|---|---|
| User account | Student: self-registration. Admin: creates staff and admin accounts | Admin: all users. Each user: own profile | Admin: role, active flag, unlock, reset password. Each user: own password and MFA | Admin: deactivate (soft). Accounts are not hard-deleted, so the audit trail stays meaningful |
| Support case | Student (own) | Student: own. Staff: assigned. Admin: all | Staff (assigned): status. Admin: assignment | Admin: archive a Closed case. Purge after the retention period by a controlled command |
| Case update (student-visible message) | Student (own open case), staff (assigned) | Student (own), staff (assigned), admin | Not editable (keeps the record honest) | Removed only with the case at purge |
| Internal staff note | Staff (assigned) | Staff (assigned), admin. Never students | Not editable | Removed only with the case at purge |
| Case history event | System, on every change | Staff (assigned), admin. Students see a reduced status timeline | Never | Removed only with the case at purge |
| Audit log entry | System only | Admin only | Never (blocked in the database) | Never by the application |

### 4.2 Role permission matrix

| Capability | Student | Staff | Admin |
|---|---|---|---|
| Register own account | Yes | No (created by admin) | No (created by admin) |
| Submit a support request | Yes | No | No |
| View a case | Own only | Assigned only | All |
| Reply to a case | Own, if not Closed or archived | Assigned, if not archived | No (oversight role) |
| See internal staff notes | Never | Assigned cases | All cases |
| Add internal staff notes | No | Assigned cases | No |
| Change case status | No | Assigned cases, following the workflow | No |
| Assign or reassign a case | No | No | Yes |
| Archive a closed case | No | No | Yes |
| Manage users and roles | No | No | Yes (not their own role or active flag) |
| View and verify the audit log | No | No | Yes |
| Download own personal data | Yes | Yes | Yes |
| Set up MFA | Optional | Required | Required |

## 5. User stories and acceptance criteria

The user stories follow the format taught in Week 3. Each has acceptance criteria that later become test cases.

| ID | User story | Acceptance criteria |
|---|---|---|
| US-01 | As a student, I want to register with my student ID and university email so that I can ask for support. | Student ID is 7 digits; email is valid; password meets the policy (SR-16); the role is always `student`; duplicate email or student ID is refused without revealing which one exists. |
| US-02 | As a student, I want to submit a support request with a category and description so that the right team can help me. | Category is one of the six allowed values; title 5 to 120 characters; description 20 to 4000 characters; status starts as New; a reference such as `SR-2026-00012` is shown; the action is audited. |
| US-03 | As a student, I want to see the status and updates of my requests so that I know what is happening. | Only own cases are listed; status, submission date, last update and assigned staff name are shown; internal notes never appear. |
| US-04 | As a student, I want to reply when staff ask me for information so that my case can continue. | Reply allowed on own case that is not Closed or archived; if the status was Awaiting Student it moves to In Progress automatically. |
| US-05 | As a support staff member, I want a list of the cases assigned to me so that I can manage my workload. | Only assigned, non-archived cases are listed; filter by status works. |
| US-06 | As a support staff member, I want to change the status of a case so that everyone sees where it stands. | Only the transitions in the workflow are allowed (FR-22); the change is stored in case history and the audit log; last updated date changes. |
| US-07 | As a support staff member, I want to add internal notes so that colleagues understand the case. | Notes are encrypted at rest, shown only to staff and admins, never editable, and audited. |
| US-08 | As an administrator, I want to assign a case to a staff member so that every request has a named owner. | Only active staff accounts can be chosen; the assignment is recorded in history and the audit log. |
| US-09 | As an administrator, I want to archive closed cases so that the active list stays clean while records are kept. | Only Closed cases can be archived; archived cases are read-only and hidden from default lists. |
| US-10 | As an administrator, I want to manage user roles and accounts so that only the right people have access. | Admin can create staff or admin accounts with a temporary password, change roles, deactivate, reactivate and unlock; cannot change own role or deactivate self; all changes are audited. |
| US-11 | As an administrator, I want to see the audit log and check its integrity so that I can investigate incidents. | Audit list with filters; integrity check reports "intact" or the first broken entry. |
| US-12 | As any user, I want my session to end safely so that nobody else can use my account on a shared computer. | Logout ends the session on the server side; idle sessions end after 20 minutes. |

## 6. Use cases

The use case format below follows the Week 3 example (UC-01 User Login). The UML use case diagram is in the Design Document.

### UC-01 Log in (all roles)

| Field | Detail |
|---|---|
| Actors | Student, Support staff, Administrator |
| Preconditions | Account exists and is active |
| Main flow | 1. User enters email and password. 2. System checks the password against the bcrypt hash. 3. For staff and admins, system asks for a 6-digit authenticator (TOTP) code and checks it. 4. System starts a new session, records `LOGIN_SUCCESS` and shows the role dashboard. |
| Alternate flows | 2a. Wrong email or password: generic message, failed count increases, `LOGIN_FAILED` recorded. 2b. Fifth failure: account locked for 15 minutes, `ACCOUNT_LOCKED` recorded. 3a. MFA not set up yet: user is taken to MFA setup first. 3b. Wrong code: rejected and counted as a failure. 4a. Temporary password: user must change it before using the system. |
| Postconditions | User is authenticated with a fresh session |
| Security controls | bcrypt, lockout, rate limiting, TOTP MFA, session regeneration, audit log |

### UC-02 Submit a support request (student)

| Field | Detail |
|---|---|
| Preconditions | Student is logged in |
| Main flow | 1. Student opens "New request". 2. Chooses a category and writes a title and description. 3. Confirms they have read the privacy notice. 4. System validates input, encrypts title and description, saves the case with status New and shows the reference. 5. `CASE_CREATED` is recorded. |
| Alternate flows | 4a. Invalid input: form shows clear messages and nothing is saved. 4b. Missing or invalid CSRF token: request refused (400). |
| Security controls | CSRF token, server-side validation, field encryption, audit log |

### UC-03 Track a request and reply (student)

| Field | Detail |
|---|---|
| Main flow | 1. Student opens "My requests". 2. Selects a case. 3. System checks ownership, records `CASE_VIEWED`, shows status, dates, assigned support and student-visible updates. 4. Student writes a reply. 5. If status was Awaiting Student, it moves to In Progress. |
| Alternate flows | 3a. Case belongs to another student: 403 page and `ACCESS_DENIED` recorded. |
| Security controls | Object-level authorisation, separate staff notes table, output encoding |

### UC-04 Manage an assigned case (staff)

| Field | Detail |
|---|---|
| Main flow | 1. Staff opens "My caseload". 2. Opens a case assigned to them. 3. Changes status, adds a student-visible update or an internal note. 4. System checks the workflow rule, saves the change, updates "last updated", writes history and audit entries. |
| Alternate flows | 2a. Case not assigned to them: 403 and `ACCESS_DENIED`. 3a. Transition not allowed (for example New to Awaiting Student): change refused with a message. |
| Security controls | RBAC, object-level check, state machine, CSRF, encryption of notes, audit log |

### UC-05 Assign and archive cases (admin)

| Field | Detail |
|---|---|
| Main flow | 1. Admin opens "All cases" and filters as needed. 2. Opens a case and picks an active staff member. 3. Later, when the case is Closed, admin archives it. |
| Alternate flows | 2a. Selected user is not active staff: refused. 3a. Case not Closed: archive refused. |
| Security controls | RBAC, allow-list validation, audit log, MFA on admin accounts |

### UC-06 Manage users and roles (admin)

| Field | Detail |
|---|---|
| Main flow | 1. Admin opens "Users". 2. Creates a staff account with a temporary password, or changes a role, deactivates, reactivates or unlocks an account. 3. System saves the change, rotates the user's session token (so old sessions end) and records the audit event. |
| Alternate flows | 2a. Admin tries to change their own role or deactivate themselves: refused. |
| Security controls | RBAC, CSRF, session invalidation, audit log |

### UC-07 Review the audit log (admin)

| Field | Detail |
|---|---|
| Main flow | 1. Admin opens "Audit log" and filters by action, user or date. 2. Runs "Verify integrity". 3. System recomputes the HMAC chain and reports the result. Both actions are audited. |
| Security controls | Append-only table, HMAC hash chain, separate audit database |

## 7. Functional requirements

| ID | Functional requirement | Linked BR |
|---|---|---|
| FR-01 | The system shall let a student register with full name, 7-digit student ID, course, university email and password. | BR-01 |
| FR-02 | The system shall always create self-registered accounts with the role `student`. | BR-01, BR-08 |
| FR-03 | The system shall authenticate users by email and password. | BR-01, BR-05, BR-08 |
| FR-04 | The system shall require a TOTP code from staff and administrators after the password step, and guide them through MFA setup on first login. | BR-08 |
| FR-05 | The system shall let any user change their own password and set up MFA. | BR-08 |
| FR-06 | The system shall force users with a temporary password to change it before continuing. | BR-08 |
| FR-07 | The system shall let users log out, ending the session. | BR-13 |
| FR-08 | The system shall let a student submit a support request with category, title and description. | BR-01 |
| FR-09 | The system shall give each case a unique reference in the form `SR-YYYY-NNNNN`. | BR-01, BR-06 |
| FR-10 | The system shall list a student's own cases with reference, category, status, submission date, last updated date and assigned support. | BR-02 |
| FR-11 | The system shall show a student the student-visible updates and a status timeline for their own case. | BR-02 |
| FR-12 | The system shall let a student reply to their own case unless it is Closed or archived. | BR-03 |
| FR-13 | The system shall move a case from Awaiting Student to In Progress when the student replies. | BR-03, BR-06 |
| FR-14 | The system shall let a student download their own personal data as a JSON file. | BR-15 |
| FR-15 | The system shall show a privacy notice explaining what data is collected, why, for how long and the student's rights. | BR-15 |
| FR-16 | The system shall list the cases assigned to a staff member, with a status filter. | BR-05 |
| FR-17 | The system shall let assigned staff change case status. | BR-06 |
| FR-18 | The system shall let assigned staff add student-visible updates. | BR-07 |
| FR-19 | The system shall let assigned staff add internal staff notes. | BR-07 |
| FR-20 | The system shall show staff and admins the full case history. | BR-07, BR-12 |
| FR-21 | The system shall update "last updated" whenever a case changes. | BR-02, BR-07 |
| FR-22 | The system shall allow only these status transitions: New to In Progress or Closed; In Progress to Awaiting Student or Closed; Awaiting Student to In Progress or Closed; Closed to In Progress (reopen, only while not archived). | BR-06 |
| FR-23 | The system shall let admins list all cases with filters (status, category, assigned staff, archived) and pagination. | BR-10 |
| FR-24 | The system shall let admins assign or reassign a case to an active staff member. | BR-09 |
| FR-25 | The system shall let admins archive Closed cases and view archived cases read-only. | BR-11 |
| FR-26 | The system shall let admins list users and create staff or admin accounts with a temporary password. | BR-08 |
| FR-27 | The system shall let admins change roles, deactivate, reactivate and unlock accounts, and reset a password to a temporary one. | BR-08 |
| FR-28 | The system shall show admins a dashboard with case counts by status, unassigned cases and locked accounts. | BR-10 |
| FR-29 | The system shall record audit events for: registration, login success and failure, lockout, logout, MFA setup and failure, password change, case created, viewed, status changed, update added, note added, assigned, archived, access denied, user created, role changed, account deactivated, reactivated, unlocked, password reset, data export, audit viewed and audit verified. | BR-13 |
| FR-30 | The system shall let admins view the audit log with filters and pagination. | BR-12 |
| FR-31 | The system shall let admins verify the integrity of the audit log. | BR-12 |
| FR-32 | The system shall provide command-line tasks to create the databases, create the first admin, load synthetic demo data, verify the audit log, generate keys, rotate the encryption key and purge archived cases older than the retention period. | BR-11, BR-14, BR-15 |
| FR-33 | The system shall show clear success and error messages after every action. | BR-02, BR-05 |

## 8. Data classification

The scenario asks for attributes to be used to reason about business value, access control and sensitivity, not only as a schema. The classification scheme has four levels:

- **Public**: safe for anyone (for example category names).
- **Internal**: needed to run the service, low harm if disclosed (for example case status).
- **Confidential**: personal data about an identifiable person; disclosure causes harm.
- **Highly Confidential**: special category data, free-text disclosures and internal opinions about a student; disclosure could cause serious harm.
- **Secret**: credentials and keys; disclosure would break the whole system.

### 8.1 Scenario attributes

| Attribute | Example (synthetic) | Classification | Reason | Who may see it | Protection |
|---|---|---|---|---|---|
| Student ID | 2400123 | Confidential | Identifies a student across university systems | Owner, assigned staff, admin | Access control; UNIQUE constraint; validated format |
| Student Name | Asha Verma | Confidential | Direct identifier | Owner, assigned staff, admin | Access control; kept in the users database, separate from case content |
| Course | MSc Data Science | Confidential | Personal data; with name it narrows identity | Owner, assigned staff, admin | Access control |
| Support Request ID | SR-2026-00012 | Internal | Reference number with no personal meaning by itself | Owner, assigned staff, admin | Object-level authorisation on every lookup |
| Support Category | Wellbeing | Confidential (Highly Confidential for Wellbeing and Disability) | The category alone can reveal that a student has a health or disability need | Owner, assigned staff, admin | Access control; allow-list validation |
| Support Request Description | Free text | Highly Confidential | Free text often contains health, disability, family or money details (special category data) | Owner, assigned staff, admin | Fernet encryption at rest; length limits; output encoding |
| Submission Date | 2026-11-02 10:15 | Internal | Needed for service levels | Owner, assigned staff, admin | Integrity constraint (NOT NULL) |
| Case Status | In Progress | Internal | Workflow state; wrong values break case management | Owner, assigned staff, admin | CHECK constraint; workflow rules |
| Internal Staff Notes | Free text | Highly Confidential | Professional opinions and sensitive details about the student; must never be shown to students | Assigned staff, admin only | Separate table; never queried for students; Fernet encryption |
| Last Updated Date | 2026-11-05 14:02 | Internal | Shows activity on the case | Owner, assigned staff, admin | Set by the server only |
| Assigned Support | Staff member | Internal | Shows accountability for the case | Owner, assigned staff, admin | Only admins can change it; audited |

### 8.2 Additional attributes identified

The scenario says the list may not be complete. The following attributes are needed for a secure and working system:

| Attribute | Classification | Why it is needed | Protection |
|---|---|---|---|
| Case title (short summary) | Highly Confidential | Lets lists show what a case is about without opening it | Fernet encryption |
| Student-visible case updates | Highly Confidential | Two-way communication replaces email | Fernet encryption; access control |
| Case history events (status changes, assignment, archive) | Internal | Consistent case management and accountability | Stored with actor and time; not editable |
| Archive flag, archived date, archived by | Internal | Archiving and retention | Admin only |
| User email (login name) | Confidential | Unique login identifier | UNIQUE constraint; lower-cased |
| Password hash | Secret | Authentication | bcrypt (never stored in plain text) |
| Role | Internal (integrity critical) | Authorisation decisions | CHECK constraint; only admins change it; audited |
| Account active flag, failed login count, locked until | Internal | Account lockout and deactivation | Server-side only |
| MFA secret | Secret | TOTP second factor | Fernet encryption |
| Session token | Secret | Lets the server end old sessions | Random 32-byte value, rotated on logout and role change |
| Audit log entries (actor, action, target, IP address, time, outcome, chain hash) | Confidential | Accountability and incident investigation | Separate database; append-only triggers; HMAC chain; admin only |
| Encryption keys, Flask secret key, audit HMAC key | Secret | Protect all other data | Environment variables only; never in the repository |

## 9. Security requirements

Security requirements are grouped by confidentiality, integrity, availability and accountability. Each one is linked to the business need that makes it necessary (Scenario, core requirement 2).

### 9.1 Confidentiality

| ID | Security requirement | Business need it protects |
|---|---|---|
| SR-01 | Passwords shall be stored only as salted bcrypt hashes with a work factor of at least 12. | BR-01, BR-08: a stolen database must not give attackers working passwords. |
| SR-02 | Case titles, descriptions, updates, internal notes and MFA secrets shall be encrypted at rest with authenticated encryption (Fernet), with keys read from environment variables and support for key rotation. | BR-04, BR-15: special category data must stay unreadable if a database file or backup is copied. |
| SR-03 | Every request for a case shall check object-level permission: students only their own, staff only assigned, admins all. | BR-04, BR-05: a student must never see another student's request. |
| SR-04 | Internal staff notes shall be stored separately and never returned in any student view. | BR-04, BR-07 |
| SR-05 | Every route shall check the user's role (deny by default). | BR-08, BR-10 |
| SR-06 | All output shall be encoded (Jinja2 auto-escaping) and a Content Security Policy shall block inline and third-party scripts. | BR-02, BR-04 |
| SR-07 | Production traffic shall use HTTPS only, with HSTS and Secure cookies. | BR-01, BR-15 |
| SR-08 | Errors shall show generic pages only; debug mode shall be off in production; no secret shall be stored in source code. | BR-15 |
| SR-09 | Only the data needed for the service shall be collected, and logs shall never contain passwords or case content. | BR-15 |

### 9.2 Integrity

| ID | Security requirement | Business need it protects |
|---|---|---|
| SR-10 | Every state-changing request shall carry a valid CSRF token. | BR-06, BR-08, BR-09 |
| SR-11 | All database access shall use parameterised queries. | BR-14 |
| SR-12 | All input shall be validated on the server with allow-lists, types and length limits. | BR-01, BR-06 |
| SR-13 | Case status changes shall follow the defined workflow only. | BR-06 |
| SR-14 | The audit log shall be append-only and tamper-evident (HMAC hash chain with a verification tool). | BR-12, BR-13 |
| SR-15 | The databases shall enforce integrity with NOT NULL, UNIQUE, CHECK and foreign key constraints and use transactions. | BR-14 |

### 9.3 Authentication and session management

| ID | Security requirement | Business need it protects |
|---|---|---|
| SR-16 | Passwords shall be 12 to 64 characters, checked against a list of common passwords and must not contain the user's email name or student ID, with no forced symbol rules (NCSC, 2018a; Temoshok et al., 2025, sec. 3.1.1.2). | BR-01, BR-08 |
| SR-17 | After 5 consecutive failed logins the account shall be locked for 15 minutes; login failure messages shall be generic. | BR-01, BR-05 |
| SR-18 | Staff and administrator accounts shall use TOTP multi-factor authentication. | BR-05, BR-08, BR-10 |
| SR-19 | Sessions shall be regenerated at login, expire after 20 minutes idle and 8 hours in total, end on the server at logout, and use HttpOnly, Secure and SameSite cookies. | BR-02, BR-05 |
| SR-20 | Staff and admin accounts shall only be created by admins, and temporary passwords shall be changed at first login. | BR-08 |

### 9.4 Availability

| ID | Security requirement | Business need it protects |
|---|---|---|
| SR-21 | Login, registration and MFA endpoints shall be rate limited per client address. | BR-14 |
| SR-22 | Request size shall be limited and form fields shall have maximum lengths. | BR-14 |
| SR-23 | Data shall be split across separate databases with transactions, and the deployment shall include backups; database errors shall be handled without exposing details. | BR-14 |

### 9.5 Accountability and assurance

| ID | Security requirement | Business need it protects |
|---|---|---|
| SR-24 | All security-relevant events listed in FR-29 shall be logged with actor, role, action, target, outcome, IP address and time. | BR-12, BR-13 |
| SR-25 | Responses shall include security headers (CSP, X-Frame-Options or frame-ancestors, X-Content-Type-Options, Referrer-Policy, HSTS in production). | BR-15 |
| SR-26 | Dependencies shall be pinned and scanned (pip-audit), and code shall be scanned with Bandit as part of the pipeline. | BR-14, BR-15 |

### 9.6 Why each kind of control is needed

**Authentication.** The case records describe students' health, money and personal lives. If anyone could act as a student or a caseworker, all other controls would be useless. Strong password hashing, lockout and MFA for staff and admins are justified because staff and admin accounts can see many students' records, so they are the most valuable target.

**Authorisation.** The scenario has three groups with very different needs. Role checks stop students from reaching staff or admin functions, and object-level checks stop a student from opening another student's case by changing a number in the address bar, which is a typical broken access control flaw. OWASP lists Broken Access Control first in its Top 10, and names this case (changing an identifier to reach another user's record) as an insecure direct object reference (OWASP Foundation, 2025a, "Description").

**Encryption.** Spreadsheets and emails were a problem because copies of sensitive data spread. Encrypting the sensitive fields means a stolen or wrongly shared database file does not reveal disclosures. Keys are kept outside the database and the repository.

**Secure data storage.** Using three databases (accounts, cases, audit) means a fault or injection in one area does not expose everything. The audit database is append-only so evidence cannot be quietly removed.

**Session management.** Students may use shared computers in libraries. Short idle timeouts, server-side logout and secure cookie flags reduce the risk that someone else continues a session.

## 10. Ethical and legal requirements

| ID | Requirement | Basis |
|---|---|---|
| ER-01 | The system shall show a privacy notice describing the controller, purposes, lawful basis, retention period and data subject rights. | UK GDPR transparency (Articles 5(1)(a), 13) |
| ER-02 | Special category data (health and disability details) shall receive extra protection: encryption, restricted access and audited viewing. | UK GDPR Article 9; DPA 2018 s. 10 and Schedule 1, Part 2 |
| ER-03 | The system shall not collect data that the service does not need (for example no date of birth, home address or phone number). | Data minimisation, Article 5(1)(c) |
| ER-04 | Archived cases shall be purged after a configurable retention period (default 6 years after archiving). | Storage limitation, Article 5(1)(e) |
| ER-05 | Students shall be able to download their own data. Requests that involve internal staff notes go to the DPO, who applies any legal exemptions. | Right of access, Article 15 |
| ER-06 | The organisation shall be able to show who accessed or changed data. | Accountability, Article 5(2) |
| ER-07 | Development, testing and demonstration shall use only synthetic data. | Ethical practice; BCS Code of Conduct |
| ER-08 | The interface shall be accessible (labels, keyboard use, contrast, clear errors). | BCS Code of Conduct clauses 1c and 1d (BCS, 2022); WCAG 2.2 used as the design guide |
| ER-09 | Security shall be designed in from the start and documented. | Data protection by design, Article 25 |

## 11. Non-functional requirements

| ID | Requirement |
|---|---|
| NFR-01 | Usability: common tasks (submit a request, update a case) take no more than three screens; every action gives clear feedback. |
| NFR-02 | Accessibility: semantic HTML, labelled fields, visible focus, skip link, colour contrast of at least 4.5:1, works at 320 pixels wide. |
| NFR-03 | Performance: pages should respond in under 500 ms for a caseload of a few thousand cases on modest hardware. |
| NFR-04 | Maintainability: modular code (blueprints, repositories, services, security modules), PEP 8 style, comments explaining why. |
| NFR-05 | Portability: runs on Windows and Linux with Python 3.12; optional container image. |
| NFR-06 | Testability: automated unit, integration, security and end-to-end tests with a coverage report. |

## 12. Preliminary threat summary

The full STRIDE model, with the data flow diagram and trust boundaries, is in the Design Document. The threats are listed here so that the traceability matrix can use their IDs.

| ID | STRIDE | Threat |
|---|---|---|
| T-01 | Spoofing | Online password guessing or credential stuffing against student or staff accounts |
| T-02 | Spoofing | A stolen staff or admin password is used to log in to a privileged account |
| T-03 | Spoofing | Session hijacking, fixation or reuse of a session cookie after logout |
| T-04 | Tampering | Cross-site request forgery makes a logged-in user change data |
| T-05 | Tampering | SQL injection through form fields or query parameters |
| T-06 | Tampering | Changing hidden fields or parameters (status value, role, IDs) to make unauthorised changes |
| T-07 | Tampering | Direct editing of database files to change case data |
| T-08 | Repudiation | A user denies changing a case, viewing a record or changing a role |
| T-09 | Repudiation | Audit entries altered or deleted to hide activity |
| T-10 | Information disclosure | A student opens another student's case by changing the case ID (IDOR) |
| T-11 | Information disclosure | Internal staff notes shown to students |
| T-12 | Information disclosure | Theft of a database file or backup exposes sensitive case details |
| T-13 | Information disclosure | Cross-site scripting steals data or sessions |
| T-14 | Information disclosure | Error pages, debug mode or secrets in the repository reveal internal details |
| T-15 | Information disclosure | Account enumeration through login or registration responses |
| T-16 | Information disclosure | Traffic intercepted because HTTPS is not used |
| T-17 | Information disclosure | Clickjacking tricks a user into clicking hidden controls |
| T-18 | Denial of service | Login endpoint flooded or password spraying |
| T-19 | Denial of service | Very large requests exhaust server resources |
| T-20 | Denial of service | Attacker deliberately locks a victim's account |
| T-21 | Denial of service | Database failure or corruption loses data |
| T-22 | Elevation of privilege | A student registers as staff or admin by adding a role parameter |
| T-23 | Elevation of privilege | A student or staff member opens admin pages directly |
| T-24 | Elevation of privilege | Staff open unassigned cases or perform admin-only actions |
| T-25 | Elevation of privilege | An admin removes their own rights or the last admin, or misuses admin rights |
| T-26 | Elevation of privilege | A demoted or deactivated user keeps using an old session |
| T-27 | Tampering / EoP | A vulnerable third-party library is exploited |

## 13. Traceability matrix

This matrix links each scenario element to the business need, the threat, the security requirement, the mitigation in the code, and the test that proves it. It is kept up to date as the system changes. Test IDs are defined in the Test Plan (`docs/04_Test_Plan.md`).

| Scenario element | Business need | Threat | Security requirement | Mitigation (where in the code) | Test |
|---|---|---|---|---|---|
| Students apply for support (Description) | BR-01 | T-01 | SR-01, SR-16, SR-17 | bcrypt hashing and password policy (`app/security/passwords.py`); lockout (`app/services/auth_service.py`) | TC-U-03, TC-U-04, TC-S-02 |
| Staff manage cases (Description) | BR-05 | T-02 | SR-18 | TOTP MFA (`app/security/mfa.py`, `app/blueprints/auth.py`) | TC-S-04, TC-S-05 |
| Shared or public computers (users interact with records) | BR-02 | T-03 | SR-19 | Session regeneration, idle and absolute timeout, session token rotation (`app/security/sessions.py`) | TC-S-06, TC-S-07, TC-S-08, TC-S-09 |
| Staff update Case Status | BR-06 | T-04 | SR-10 | Flask-WTF CSRF on every form (`app/extensions.py`) | TC-S-10 |
| All forms and filters | BR-14 | T-05 | SR-11, SR-12 | Parameterised `sqlite3` queries (`app/repositories/`) and WTForms validation (`app/forms/`) | TC-S-11 |
| Case Status values | BR-06 | T-06 | SR-12, SR-13 | Workflow rules (`app/services/case_workflow.py`) and allow-list fields | TC-U-07, TC-S-13 |
| Support Request Description stored | BR-04 | T-07, T-12 | SR-02 | Fernet authenticated encryption (`app/security/crypto.py`) | TC-U-01, TC-S-14, TC-S-20 |
| Poor auditing (Description) | BR-13 | T-08 | SR-24 | `record_event()` called for every action (`app/audit.py`) | TC-S-17 |
| Audit and accountability needs | BR-12 | T-09 | SR-14 | Append-only triggers and HMAC chain (`app/schema/audit.sql`, `app/audit.py`) | TC-U-09, TC-S-15, TC-S-16 |
| Student views own records | BR-04 | T-10 | SR-03 | `can_view_case()` object check (`app/security/access.py`) | TC-S-18 |
| Internal Staff Notes attribute | BR-04 | T-11 | SR-04 | Separate `staff_notes` table, student template never receives notes | TC-S-19 |
| Sensitive data at rest | BR-15 | T-12 | SR-02, SR-09 | Encrypted columns; three separate databases | TC-S-20, TC-S-32 |
| Free-text description and updates | BR-02 | T-13 | SR-06 | Jinja2 auto-escaping and CSP (`app/extensions.py`) | TC-S-21, TC-S-23 |
| Security concerns in current process | BR-15 | T-14 | SR-08 | Custom error handlers (`app/errors.py`), production config checks (`app/config.py`) | TC-S-22, TC-S-30 |
| Login and registration | BR-01 | T-15 | SR-17 | Generic messages and dummy hash check (`app/services/auth_service.py`) | TC-S-03 |
| Data in transit | BR-15 | T-16, T-17 | SR-07, SR-25 | Flask-Talisman HTTPS, HSTS and frame-ancestors | TC-S-23, TC-S-31 |
| Service availability | BR-14 | T-18 | SR-21 | Flask-Limiter on login, register and MFA | TC-S-24 |
| Service availability | BR-14 | T-19 | SR-22 | `MAX_CONTENT_LENGTH` and field length limits | TC-S-25 |
| Service availability | BR-14 | T-20 | SR-17 | Lockout expires after 15 minutes; admin unlock | TC-S-33 |
| Service availability | BR-14 | T-21 | SR-15, SR-23 | Constraints, transactions, WAL mode, backup steps in the Deployment Guide | TC-U-10, TC-I-02 |
| Role-based distinctions | BR-08 | T-22 | SR-20 | Registration fixes role to `student` (`app/services/user_service.py`) | TC-S-12 |
| Administrators manage system oversight | BR-10 | T-23 | SR-05 | `@roles_required` on every admin route (`app/security/access.py`) | TC-S-26 |
| Assigned Support attribute | BR-05, BR-09 | T-24 | SR-03, SR-05 | Assigned-staff check, admin-only assignment and archive | TC-S-27 |
| Administrators manage users | BR-08 | T-25 | SR-05, SR-24 | Self-protection rules and audit (`app/blueprints/admin.py`) | TC-S-28 |
| Role changes | BR-08 | T-26 | SR-19 | Session token rotation on role change or deactivation | TC-S-29 |
| Use of third-party libraries | BR-14 | T-27 | SR-26 | Pinned `requirements.txt`, pip-audit and Bandit in CI | SCAN-01, SCAN-02 |
| Special category data (ethics) | BR-15 | T-12 | ER-02, ER-05 | Encryption, privacy notice, data export (`app/blueprints/account.py`) | TC-I-14, TC-S-20 |

## 14. Sign-off criteria

The requirements are met when every FR has a working feature, every SR is implemented and covered by at least one passing test or scan, and every row of the traceability matrix has evidence in the Test Report.

Keeping security requirements, risks and design decisions linked in this way follows the NIST Secure Software Development Framework, which asks teams to define security requirements first and to track requirements, risks and design decisions together (Souppaya, Scarfone and Dodson, 2022, p. 5, PO.1; p. 11, PW.1.2).

## References

BCS, The Chartered Institute for IT (2022) *Code of Conduct for BCS Members*. Version 8. Swindon: BCS. Available at: https://www.bcs.org/media/2211/bcs-code-of-conduct.pdf (Accessed: 6 December 2026).

Data Protection Act 2018, c. 12. Available at: https://www.legislation.gov.uk/ukpga/2018/12/contents (Accessed: 6 December 2026).

Information Commissioner's Office (ICO) (2026a) *Special category data*. Available at: https://ico.org.uk/for-organisations/uk-gdpr-guidance-and-resources/lawful-basis/special-category-data/ (Accessed: 6 December 2026).

National Cyber Security Centre (NCSC) (2018a) *Password policy: updating your approach*. Available at: https://www.ncsc.gov.uk/collection/passwords/updating-your-approach (Accessed: 6 December 2026).

OWASP Foundation (2025a) *A01:2025 Broken Access Control*. Available at: https://top10.owasp.org/2025/A01_2025-Broken_Access_Control/ (Accessed: 6 December 2026).

Regulation (EU) 2016/679 of the European Parliament and of the Council of 27 April 2016 on the protection of natural persons with regard to the processing of personal data and on the free movement of such data (United Kingdom General Data Protection Regulation). Available at: https://www.legislation.gov.uk/eur/2016/679/contents (Accessed: 6 December 2026).

Souppaya, M., Scarfone, K. and Dodson, D. (2022) *Secure Software Development Framework (SSDF) Version 1.1: Recommendations for Mitigating the Risk of Software Vulnerabilities*. NIST Special Publication 800-218. Gaithersburg, MD: National Institute of Standards and Technology. Available at: https://doi.org/10.6028/NIST.SP.800-218 (Accessed: 6 December 2026).

Temoshok, D., Fenton, J., Choong, Y.-Y., Lefkovitz, N., Regenscheid, A., Galluzzo, R. and Richer, J. (2025) *Digital Identity Guidelines: Authentication and Authenticator Management*. NIST Special Publication 800-63B-4. Gaithersburg, MD: National Institute of Standards and Technology. Available at: https://pages.nist.gov/800-63-4/sp800-63b.html (Accessed: 6 December 2026).
