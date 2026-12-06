# Automated test results

Generated from a real pytest run (JUnit XML). Total tests: 210.

| Level | Passed | Failed | Skipped |
|---|---|---|---|
| e2e | 4 | 0 | 0 |
| integration | 30 | 0 | 0 |
| security | 69 | 0 | 0 |
| unit | 107 | 0 | 0 |

| Level | Test | Test case ID and purpose | Result | Time (s) |
|---|---|---|---|---|
| e2e | test_user_journeys::test_student_registers_submits_and_follows_a_request | TC-E-01: register, log in, submit a request, see it, reply. | PASS | 4.06 |
| e2e | test_user_journeys::test_case_moves_through_every_role | TC-E-02: admin assigns, staff asks for information, student replies, | PASS | 10.47 |
| e2e | test_user_journeys::test_security_behaviour_in_the_browser | TC-E-03: another student's case is refused; after logout the back | PASS | 2.84 |
| e2e | test_user_journeys::test_mobile_layout_and_accessibility_basics | TC-E-04: phone-sized screen, working menu button, labelled inputs, skip link. | PASS | 1.91 |
| integration | test_auth_and_account::test_register_then_login_reaches_student_dashboard | TC-I-01 | PASS | 0.38 |
| integration | test_auth_and_account::test_three_separate_database_files | TC-I-02: accounts, cases and audit data live in separate SQLite files in WAL mode. | PASS | 0.26 |
| integration | test_auth_and_account::test_duplicate_registration_gives_neutral_message | TC-I-03: same message whether the email or the student ID is taken. | PASS | 0.28 |
| integration | test_auth_and_account::test_staff_first_login_requires_mfa_setup | TC-I-04: a new staff account must set up TOTP before reaching any page. | PASS | 0.45 |
| integration | test_auth_and_account::test_logout_ends_the_session | TC-I-05 | PASS | 0.43 |
| integration | test_auth_and_account::test_logout_requires_post | TC-I-05: a link or image on another site cannot log the user out. | PASS | 0.38 |
| integration | test_auth_and_account::test_change_password_and_forced_change | TC-I-06: temporary passwords must be changed before anything else. | PASS | 0.32 |
| integration | test_auth_and_account::test_change_password_rejects_wrong_current_password | TC-I-06 | PASS | 0.42 |
| integration | test_auth_and_account::test_student_can_switch_on_mfa | TC-I-06: optional two-step login for students. | PASS | 0.50 |
| integration | test_auth_and_account::test_data_export_contains_own_data_but_no_staff_notes | TC-I-14: right of access (UK GDPR Article 15). | PASS | 0.49 |
| integration | test_case_management::test_student_submits_request_and_sees_it | TC-I-07: created with status New, a reference, encrypted text and an audit entry. | PASS | 0.50 |
| integration | test_case_management::test_student_reply_moves_awaiting_student_to_in_progress | TC-I-08 | PASS | 0.68 |
| integration | test_case_management::test_student_cannot_reply_to_closed_case | TC-I-09 | PASS | 0.60 |
| integration | test_case_management::test_staff_handles_assigned_case | TC-I-10: caseload, status change, message, internal note and history. | PASS | 0.66 |
| integration | test_case_management::test_admin_assigns_case_and_staff_receives_it | TC-I-11 | PASS | 0.57 |
| integration | test_case_management::test_admin_cannot_assign_to_a_student_or_twice | TC-I-11: only active staff accounts are valid assignees. | PASS | 0.52 |
| integration | test_case_management::test_archive_only_after_closing | TC-I-12: open cases cannot be archived; archived cases become read-only. | PASS | 0.84 |
| integration | test_case_management::test_admin_filters_and_overview | TC-I-15: dashboard figures and fixed-query filters. | PASS | 0.49 |
| integration | test_case_management::test_admin_user_management | TC-I-13: create, change role, deactivate, reactivate, unlock, reset password and MFA. | PASS | 0.72 |
| integration | test_case_management::test_student_role_cannot_be_changed | TC-I-13: student accounts keep the student role. | PASS | 0.61 |
| integration | test_case_management::test_audit_log_view_filters_and_verify | TC-I-15: the audit log is viewable, filterable and verifiable. | PASS | 0.71 |
| integration | test_cli_and_errors::test_init_db_and_seed_demo | TC-I-16: databases are created and synthetic demo data is loaded once. | PASS | 0.34 |
| integration | test_cli_and_errors::test_demo_tools_can_be_disabled | TC-I-16: in production the demo helpers refuse to run. | PASS | 0.17 |
| integration | test_cli_and_errors::test_totp_code_and_verify_audit | TC-I-16 | PASS | 0.30 |
| integration | test_cli_and_errors::test_create_admin_command | TC-I-16: first administrator, with the password policy enforced. | PASS | 0.15 |
| integration | test_cli_and_errors::test_generate_keys_prints_valid_values | TC-I-16 | PASS | 0.15 |
| integration | test_cli_and_errors::test_keygen_module_works_on_a_fresh_copy_without_any_keys | TC-I-16 (DEF-08): the README set-up step must work before .env has keys. | PASS | 0.72 |
| integration | test_cli_and_errors::test_rotate_encryption_key | TC-I-16: after rotation all data is readable with the new key alone. | PASS | 0.30 |
| integration | test_cli_and_errors::test_purge_archived_after_retention_period | TC-I-16 / ER-04: storage limitation. | PASS | 0.39 |
| integration | test_cli_and_errors::test_error_pages | TC-I-17: friendly 404 and 405 pages. | PASS | 0.18 |
| security | test_denial_and_privilege::test_login_is_rate_limited | TC-S-24 / T-18: too many login attempts from one address get 429. | PASS | 0.34 |
| security | test_denial_and_privilege::test_very_large_request_is_refused | TC-S-25 / T-19: bodies over 64 KB are rejected before processing. | PASS | 0.19 |
| security | test_denial_and_privilege::test_too_many_form_fields_are_refused | TC-S-25 / T-19: a multipart request with hundreds of parts is rejected | PASS | 0.18 |
| security | test_denial_and_privilege::test_lockout_ends_by_itself_and_admin_can_unlock | TC-S-33 / T-20: a deliberate lockout only blocks the victim for a short time. | PASS | 0.82 |
| security | test_denial_and_privilege::test_registration_cannot_choose_a_role | TC-S-12 / T-22: an extra role=admin field is ignored. | PASS | 0.24 |
| security | test_denial_and_privilege::test_student_cannot_reach_staff_or_admin_pages[/staff/] | TC-S-26 / T-23 | PASS | 0.41 |
| security | test_denial_and_privilege::test_student_cannot_reach_staff_or_admin_pages[/admin/] | TC-S-26 / T-23 | PASS | 0.40 |
| security | test_denial_and_privilege::test_student_cannot_reach_staff_or_admin_pages[/admin/cases] | TC-S-26 / T-23 | PASS | 0.40 |
| security | test_denial_and_privilege::test_student_cannot_reach_staff_or_admin_pages[/admin/users] | TC-S-26 / T-23 | PASS | 0.41 |
| security | test_denial_and_privilege::test_student_cannot_reach_staff_or_admin_pages[/admin/audit] | TC-S-26 / T-23 | PASS | 0.38 |
| security | test_denial_and_privilege::test_student_cannot_reach_staff_or_admin_pages[/admin/users/new] | TC-S-26 / T-23 | PASS | 0.39 |
| security | test_denial_and_privilege::test_staff_cannot_reach_admin_or_student_pages[/admin/] | TC-S-26 / T-23 | PASS | 0.54 |
| security | test_denial_and_privilege::test_staff_cannot_reach_admin_or_student_pages[/admin/users] | TC-S-26 / T-23 | PASS | 0.41 |
| security | test_denial_and_privilege::test_staff_cannot_reach_admin_or_student_pages[/admin/audit] | TC-S-26 / T-23 | PASS | 0.41 |
| security | test_denial_and_privilege::test_staff_cannot_reach_admin_or_student_pages[/student/] | TC-S-26 / T-23 | PASS | 0.45 |
| security | test_denial_and_privilege::test_staff_cannot_do_admin_case_actions | TC-S-27 / T-24: assign and archive are admin-only, even with a valid token. | PASS | 0.47 |
| security | test_denial_and_privilege::test_admin_cannot_change_own_role_or_deactivate_self | TC-S-28 / T-25 | PASS | 0.51 |
| security | test_denial_and_privilege::test_last_active_admin_is_protected | TC-S-28 / T-25: even another admin cannot remove the only remaining admin. | PASS | 0.48 |
| security | test_denial_and_privilege::test_deactivated_or_demoted_users_lose_access_at_once | TC-S-29 / T-26: the old session stops working on the very next request. | PASS | 0.64 |
| security | test_information_disclosure::test_student_cannot_open_another_students_case | TC-S-18 / T-10 (IDOR): changing the number in the URL gives 403. | PASS | 0.42 |
| security | test_information_disclosure::test_staff_cannot_open_cases_of_colleagues | TC-S-18 / T-10 | PASS | 0.41 |
| security | test_information_disclosure::test_students_never_see_internal_notes | TC-S-19 / T-11: not the note text, not the notes panel, not even the event. | PASS | 0.46 |
| security | test_information_disclosure::test_sensitive_text_is_not_stored_in_plain_text | TC-S-20 / T-12: read the raw database files (and WAL files) like a thief would. | PASS | 0.50 |
| security | test_information_disclosure::test_passwords_are_bcrypt_hashes | TC-S-32: the users table holds hashes only. | PASS | 0.33 |
| security | test_information_disclosure::test_script_in_user_text_is_shown_as_text | TC-S-21 / T-13: stored XSS payloads are escaped on every page. | PASS | 0.78 |
| security | test_information_disclosure::test_security_headers_on_every_response | TC-S-23 / T-13, T-17: CSP, framing, sniffing, referrer and permissions. | PASS | 0.55 |
| security | test_information_disclosure::test_templates_have_no_inline_scripts | TC-S-23: keeps the strict CSP working (no inline <script> or on* handlers). | PASS | 0.01 |
| security | test_information_disclosure::test_production_forces_https_and_hsts | TC-S-31 / T-16: plain HTTP is redirected; HTTPS responses carry HSTS. | PASS | 0.22 |
| security | test_information_disclosure::test_unknown_host_header_is_refused | TC-S-31: with TRUSTED_HOSTS set, requests for another host name are rejected. | PASS | 0.10 |
| security | test_information_disclosure::test_production_has_debug_off | TC-S-22 / T-14 | PASS | 0.06 |
| security | test_information_disclosure::test_production_refuses_to_start_without_secrets | TC-S-30 / T-14: no default or empty keys are ever used. | PASS | 0.01 |
| security | test_information_disclosure::test_env_file_is_ignored_by_git | TC-S-30: the real .env (secrets) can never be committed. | PASS | 0.00 |
| security | test_repudiation::test_key_actions_are_recorded_with_who_what_when | TC-S-17: every important action leaves an attributable audit entry. | PASS | 0.74 |
| security | test_repudiation::test_audit_entries_never_hold_secrets_or_case_text | TC-S-17 / SR-09: data minimisation in the audit log. | PASS | 0.49 |
| security | test_repudiation::test_denied_access_is_recorded | TC-S-17: failed attempts are evidence too. | PASS | 0.62 |
| security | test_spoofing::test_protected_pages_need_login[/dashboard] | TC-S-01: no credentials, no access (redirect to the login page). | PASS | 0.19 |
| security | test_spoofing::test_protected_pages_need_login[/student/] | TC-S-01: no credentials, no access (redirect to the login page). | PASS | 0.19 |
| security | test_spoofing::test_protected_pages_need_login[/student/cases/new] | TC-S-01: no credentials, no access (redirect to the login page). | PASS | 0.18 |
| security | test_spoofing::test_protected_pages_need_login[/staff/] | TC-S-01: no credentials, no access (redirect to the login page). | PASS | 0.16 |
| security | test_spoofing::test_protected_pages_need_login[/admin/] | TC-S-01: no credentials, no access (redirect to the login page). | PASS | 0.19 |
| security | test_spoofing::test_protected_pages_need_login[/admin/users] | TC-S-01: no credentials, no access (redirect to the login page). | PASS | 0.18 |
| security | test_spoofing::test_protected_pages_need_login[/admin/audit] | TC-S-01: no credentials, no access (redirect to the login page). | PASS | 0.20 |
| security | test_spoofing::test_protected_pages_need_login[/account/] | TC-S-01: no credentials, no access (redirect to the login page). | PASS | 0.21 |
| security | test_spoofing::test_protected_pages_need_login[/account/password] | TC-S-01: no credentials, no access (redirect to the login page). | PASS | 0.17 |
| security | test_spoofing::test_five_failures_lock_the_account | TC-S-02 / T-01: after 5 wrong passwords even the right password is refused. | PASS | 0.60 |
| security | test_spoofing::test_same_message_for_unknown_wrong_and_locked | TC-S-03 / T-15: the response does not reveal whether an account exists. | PASS | 0.44 |
| security | test_spoofing::test_staff_login_needs_a_valid_totp_code | TC-S-04 / T-02: the password alone is not enough for staff and admins. | PASS | 0.59 |
| security | test_spoofing::test_totp_code_cannot_be_replayed | TC-S-05 / T-02: a code seen once (shoulder surfing) cannot be reused. | PASS | 0.48 |
| security | test_spoofing::test_wrong_mfa_codes_count_towards_lockout | TC-S-04: guessing codes locks the account like guessing passwords. | PASS | 0.62 |
| security | test_spoofing::test_mfa_step_expires_after_five_minutes | TC-S-04: a half-finished login cannot be resumed much later. | PASS | 0.42 |
| security | test_spoofing::test_session_cookie_flags | TC-S-06 / T-03: HttpOnly and SameSite always; Secure in production. | PASS | 0.56 |
| security | test_spoofing::test_copied_cookie_is_useless_after_logout | TC-S-07 / T-03: logout rotates the session token, so a stolen copy of | PASS | 0.59 |
| security | test_spoofing::test_idle_and_absolute_timeouts | TC-S-08 / T-03: 20 minutes idle or 8 hours in total ends the session. | PASS | 0.48 |
| security | test_spoofing::test_session_is_regenerated_at_login | TC-S-09 / T-03 (session fixation): anything planted before login is discarded. | PASS | 0.39 |
| security | test_spoofing::test_login_ignores_next_parameter | Open redirect: a crafted ?next= link cannot send the user to another site. | PASS | 0.37 |
| security | test_tampering::test_post_without_csrf_token_is_rejected[/auth/login-data0] | TC-S-10 / T-04 | PASS | 0.24 |
| security | test_tampering::test_post_without_csrf_token_is_rejected[/auth/register-data1] | TC-S-10 / T-04 | PASS | 0.23 |
| security | test_tampering::test_logged_in_actions_need_a_valid_token | TC-S-10 / T-04: a forged form from another site cannot change a case. | PASS | 0.60 |
| security | test_tampering::test_sql_injection_in_login_does_nothing[' OR '1'='1] | TC-S-11 / T-05: parameterised queries treat input as data only. | PASS | 0.42 |
| security | test_tampering::test_sql_injection_in_login_does_nothing[admin@x.ac.uk'--] | TC-S-11 / T-05: parameterised queries treat input as data only. | PASS | 0.42 |
| security | test_tampering::test_sql_injection_in_login_does_nothing[" OR 1=1; DROP TABLE users;--] | TC-S-11 / T-05: parameterised queries treat input as data only. | PASS | 0.44 |
| security | test_tampering::test_sql_injection_in_login_does_nothing[' UNION SELECT password_hash FROM users--] | TC-S-11 / T-05: parameterised queries treat input as data only. | PASS | 0.37 |
| security | test_tampering::test_sql_injection_in_admin_filters | TC-S-11 / T-05 | PASS | 0.61 |
| security | test_tampering::test_invalid_status_transition_is_refused | TC-S-13 / T-06: New is not allowed after In Progress, whatever the browser sends. | PASS | 0.56 |
| security | test_tampering::test_assigning_to_a_made_up_staff_id_is_refused | TC-S-13 / T-06 | PASS | 0.60 |
| security | test_tampering::test_tampered_ciphertext_is_detected_not_shown | TC-S-14 / T-07 and TC-S-22: an edited encrypted value fails the HMAC check; | PASS | 0.51 |
| security | test_tampering::test_audit_log_cannot_be_updated_or_deleted | TC-S-15 / T-09: append-only triggers. | PASS | 0.30 |
| security | test_tampering::test_integrity_check_reports_tampering_to_admin | TC-S-16 / T-09: after someone bypasses the triggers, the admin is warned. | PASS | 0.56 |
| security | test_tampering::test_password_change_form_needs_csrf | TC-S-10 | PASS | 0.51 |
| unit | test_audit_chain::test_empty_log_verifies | TC-U-09 | PASS | 0.17 |
| unit | test_audit_chain::test_entries_form_a_valid_chain | TC-U-09: each entry points to the hash of the one before it. | PASS | 0.20 |
| unit | test_audit_chain::test_hash_depends_on_the_secret_key | TC-U-09: without the key nobody can produce a matching hash. | PASS | 0.18 |
| unit | test_audit_chain::test_edited_entry_is_detected | TC-U-09: an attacker drops the trigger and edits a row; verification finds it. | PASS | 0.20 |
| unit | test_audit_chain::test_deleted_entry_is_detected | TC-U-09: removing an entry from the middle breaks the chain. | PASS | 0.20 |
| unit | test_audit_chain::test_details_are_trimmed_and_kept_on_one_line | Log injection: line breaks in user-controlled text are removed. | PASS | 0.17 |
| unit | test_audit_chain::test_unknown_outcome_is_refused | TC-U-09: only success, failure or denied can be recorded. | PASS | 0.17 |
| unit | test_audit_chain::test_audit_connection_is_separate_database | The audit log lives in its own database file (data segregation). | PASS | 0.17 |
| unit | test_crypto::test_encrypt_decrypt_round_trip | TC-U-01: text survives encryption and decryption unchanged, and the | PASS | 0.00 |
| unit | test_crypto::test_same_text_gives_different_tokens | TC-U-01: a random IV is used, so equal values cannot be spotted in the database. | PASS | 0.00 |
| unit | test_crypto::test_unicode_text_round_trip | TC-U-01: names and text in other scripts are handled correctly. | PASS | 0.00 |
| unit | test_crypto::test_tampered_token_is_rejected | TC-U-02: changing one character of the stored token is detected (HMAC check). | PASS | 0.00 |
| unit | test_crypto::test_wrong_key_cannot_decrypt | TC-U-02: a database copied to another system is useless without the key. | PASS | 0.00 |
| unit | test_crypto::test_decryption_error_message_is_generic | TC-U-02: the error does not reveal key material or library internals. | PASS | 0.00 |
| unit | test_crypto::test_key_rotation_keeps_old_data_readable | TC-U-02: with [new, old] keys, old data still decrypts and rotate() | PASS | 0.00 |
| unit | test_crypto::test_cipher_needs_at_least_one_key | TC-U-02: the cipher cannot be created without a key (fail securely). | PASS | 0.00 |
| unit | test_crypto::test_generated_keys_are_valid_fernet_keys | TC-U-01: generate-keys produces valid, different Fernet keys. | PASS | 0.00 |
| unit | test_database_and_models::test_role_check_constraint | TC-U-10: the database itself refuses an unknown role. | PASS | 0.17 |
| unit | test_database_and_models::test_email_is_unique_ignoring_case | TC-U-10 | PASS | 0.16 |
| unit | test_database_and_models::test_status_and_category_check_constraints | TC-U-10 | PASS | 0.16 |
| unit | test_database_and_models::test_only_closed_cases_can_be_archived_in_the_database | TC-U-10: second line of defence for the archive rule. | PASS | 0.18 |
| unit | test_database_and_models::test_reference_format_and_cascade_delete | TC-U-10: readable unique reference; deleting a case removes its notes and history. | PASS | 0.20 |
| unit | test_database_and_models::test_transaction_rolls_back_on_error | TC-U-10: a failure half-way leaves no partial data. | PASS | 0.20 |
| unit | test_database_and_models::test_get_many_and_lookup_helpers | TC-U-10: several users in one parameterised query. | PASS | 0.19 |
| unit | test_database_and_models::test_search_filters_use_fixed_sql | TC-U-10: filter values are bound parameters, never part of the SQL text. | PASS | 0.15 |
| unit | test_database_and_models::test_audit_like_search_escapes_wildcards | TC-U-10: % typed by a user is matched literally, not as a wildcard. | PASS | 0.15 |
| unit | test_database_and_models::test_missing_secrets_stop_start_up | TC-U-11 / TC-S-30: fail securely. | PASS | 0.00 |
| unit | test_database_and_models::test_invalid_fernet_key_is_refused | TC-U-11 | PASS | 0.00 |
| unit | test_database_and_models::test_production_refuses_debug_and_demo_tools | TC-U-11 | PASS | 0.00 |
| unit | test_database_and_models::test_unknown_environment_falls_back_to_production | TC-U-11: secure default. | PASS | 0.00 |
| unit | test_database_and_models::test_local_time_formatting_handles_british_summer_time | TC-U-12: stored UTC is shown in UK local time. | PASS | 0.00 |
| unit | test_database_and_models::test_log_filter_removes_line_breaks | TC-U-12: log injection protection. | PASS | 0.00 |
| unit | test_database_and_models::test_user_identity_and_safe_repr | TC-U-12: session identity includes the token; secrets never appear in repr. | PASS | 0.00 |
| unit | test_forms_validation::test_valid_registration_passes | TC-U-06 | PASS | 0.14 |
| unit | test_forms_validation::test_student_id_must_be_seven_digits[240010] | TC-U-06 | PASS | 0.14 |
| unit | test_forms_validation::test_student_id_must_be_seven_digits[24001011] | TC-U-06 | PASS | 0.15 |
| unit | test_forms_validation::test_student_id_must_be_seven_digits[24OO101] | TC-U-06 | PASS | 0.14 |
| unit | test_forms_validation::test_student_id_must_be_seven_digits[2400 101] | TC-U-06 | PASS | 0.14 |
| unit | test_forms_validation::test_student_id_must_be_seven_digits[] | TC-U-06 | PASS | 0.14 |
| unit | test_forms_validation::test_bad_names_are_rejected[<script>x</script>] | TC-U-06: names allow letters with spaces, hyphens, apostrophes and dots only. | PASS | 0.14 |
| unit | test_forms_validation::test_bad_names_are_rejected[Robert'); DROP TABLE users;--] | TC-U-06: names allow letters with spaces, hyphens, apostrophes and dots only. | PASS | 0.14 |
| unit | test_forms_validation::test_bad_names_are_rejected[A] | TC-U-06: names allow letters with spaces, hyphens, apostrophes and dots only. | PASS | 0.14 |
| unit | test_forms_validation::test_bad_names_are_rejected[J0hn Smith] | TC-U-06: names allow letters with spaces, hyphens, apostrophes and dots only. | PASS | 0.14 |
| unit | test_forms_validation::test_bad_names_are_rejected[Asha\x00Verma] | TC-U-06: names allow letters with spaces, hyphens, apostrophes and dots only. | PASS | 0.15 |
| unit | test_forms_validation::test_real_world_names_are_accepted[Asha Verma] | TC-U-06: the name rule must not block real names, including non-English letters. | PASS | 0.16 |
| unit | test_forms_validation::test_real_world_names_are_accepted[Mary-Jane O'Neil] | TC-U-06: the name rule must not block real names, including non-English letters. | PASS | 0.14 |
| unit | test_forms_validation::test_real_world_names_are_accepted[J. R. Tolkien] | TC-U-06: the name rule must not block real names, including non-English letters. | PASS | 0.14 |
| unit | test_forms_validation::test_real_world_names_are_accepted[Zo\xeb Saldana] | TC-U-06: the name rule must not block real names, including non-English letters. | PASS | 0.14 |
| unit | test_forms_validation::test_real_world_names_are_accepted[\u092a\u094d\u0930\u0936\u093e\u0902\u0924] | TC-U-06: the name rule must not block real names, including non-English letters. | PASS | 0.14 |
| unit | test_forms_validation::test_email_outside_university_domain_is_rejected | TC-U-06: only the configured student domain may self-register. | PASS | 0.14 |
| unit | test_forms_validation::test_passwords_must_match | TC-U-06 | PASS | 0.14 |
| unit | test_forms_validation::test_privacy_notice_must_be_acknowledged | TC-U-06: transparency requirement ER-01. | PASS | 0.15 |
| unit | test_forms_validation::test_registration_form_has_no_role_field | TC-U-06 / T-22: there is no way to choose a role while registering. | PASS | 0.17 |
| unit | test_forms_validation::test_valid_case_passes | TC-U-06 | PASS | 0.17 |
| unit | test_forms_validation::test_category_must_come_from_the_allow_list[Medical] | TC-U-06: tampered select values are refused. | PASS | 0.17 |
| unit | test_forms_validation::test_category_must_come_from_the_allow_list[wellbeing ] | TC-U-06: tampered select values are refused. | PASS | 0.13 |
| unit | test_forms_validation::test_category_must_come_from_the_allow_list[] | TC-U-06: tampered select values are refused. | PASS | 0.14 |
| unit | test_forms_validation::test_category_must_come_from_the_allow_list[Wellbeing' OR '1'='1] | TC-U-06: tampered select values are refused. | PASS | 0.14 |
| unit | test_forms_validation::test_length_limits[title-Hi] | TC-U-06: length limits protect storage and the layout. | PASS | 0.14 |
| unit | test_forms_validation::test_length_limits[title-value1] | TC-U-06: length limits protect storage and the layout. | PASS | 0.14 |
| unit | test_forms_validation::test_length_limits[description-too short] | TC-U-06: length limits protect storage and the layout. | PASS | 0.15 |
| unit | test_forms_validation::test_length_limits[description-value3] | TC-U-06: length limits protect storage and the layout. | PASS | 0.24 |
| unit | test_forms_validation::test_control_characters_are_rejected_but_new_lines_allowed | TC-U-06 | PASS | 0.14 |
| unit | test_forms_validation::test_status_must_be_one_of_the_offered_choices | TC-U-06: a status that the workflow did not offer fails validation. | PASS | 0.14 |
| unit | test_mfa::test_new_secret_is_long_and_random | TC-U-05: 32 base32 characters = 160 bits of randomness. | PASS | 0.00 |
| unit | test_mfa::test_correct_code_is_accepted_and_returns_its_time_step | TC-U-05 | PASS | 0.00 |
| unit | test_mfa::test_code_from_previous_step_is_accepted_for_clock_drift | TC-U-05: one 30-second step either side is allowed. | PASS | 0.00 |
| unit | test_mfa::test_code_from_two_minutes_ago_is_rejected | TC-U-05 | PASS | 0.00 |
| unit | test_mfa::test_wrong_code_is_rejected | TC-U-05 | PASS | 0.00 |
| unit | test_mfa::test_reused_code_is_rejected | TC-U-05 / TC-S-05: replay protection using the last accepted step. | PASS | 0.00 |
| unit | test_mfa::test_badly_formed_codes_are_rejected | TC-U-05 | PASS | 0.00 |
| unit | test_mfa::test_provisioning_uri_and_qr_image | TC-U-05: the QR code is a real PNG holding an otpauth link. | PASS | 0.05 |
| unit | test_passwords::test_hash_is_bcrypt_and_not_plain_text | TC-U-03: the stored value is a bcrypt hash, never the password itself. | PASS | 0.14 |
| unit | test_passwords::test_same_password_gets_different_salts | TC-U-03: a random salt means equal passwords do not give equal hashes. | PASS | 0.14 |
| unit | test_passwords::test_verify_accepts_right_and_rejects_wrong_password | TC-U-03 | PASS | 0.14 |
| unit | test_passwords::test_verify_with_damaged_hash_returns_false | TC-U-03: a corrupted hash must fail closed (no login), not crash. | PASS | 0.13 |
| unit | test_passwords::test_work_factor_is_taken_from_config | TC-U-03: production uses 12 rounds; the test config uses 4 for speed. | PASS | 0.42 |
| unit | test_passwords::test_dummy_verify_runs_without_error | TC-U-03: the timing-equaliser for unknown emails works. | PASS | 0.14 |
| unit | test_passwords::test_good_password_passes_policy | TC-U-04 | PASS | 0.00 |
| unit | test_passwords::test_short_password_is_rejected | TC-U-04 | PASS | 0.00 |
| unit | test_passwords::test_too_long_password_is_rejected | TC-U-04: bcrypt ignores bytes after 72, so very long passwords are refused. | PASS | 0.00 |
| unit | test_passwords::test_multibyte_password_over_72_bytes_is_rejected | TC-U-04: 40 characters of 3 bytes each is 120 bytes, over the bcrypt limit. | PASS | 0.00 |
| unit | test_passwords::test_common_password_is_rejected | TC-U-04: case does not matter for the block list. | PASS | 0.00 |
| unit | test_passwords::test_password_containing_email_name_is_rejected | TC-U-04 | PASS | 0.00 |
| unit | test_passwords::test_password_containing_student_id_is_rejected | TC-U-04 | PASS | 0.00 |
| unit | test_passwords::test_repetitive_password_is_rejected | TC-U-04 | PASS | 0.00 |
| unit | test_workflow_and_access::test_allowed_transitions[New-In Progress] | TC-U-07 | PASS | 0.00 |
| unit | test_workflow_and_access::test_allowed_transitions[New-Closed] | TC-U-07 | PASS | 0.00 |
| unit | test_workflow_and_access::test_allowed_transitions[In Progress-Awaiting Student] | TC-U-07 | PASS | 0.00 |
| unit | test_workflow_and_access::test_allowed_transitions[In Progress-Closed] | TC-U-07 | PASS | 0.00 |
| unit | test_workflow_and_access::test_allowed_transitions[Awaiting Student-In Progress] | TC-U-07 | PASS | 0.00 |
| unit | test_workflow_and_access::test_allowed_transitions[Awaiting Student-Closed] | TC-U-07 | PASS | 0.00 |
| unit | test_workflow_and_access::test_allowed_transitions[Closed-In Progress] | TC-U-07 | PASS | 0.00 |
| unit | test_workflow_and_access::test_refused_transitions[New-Awaiting Student] | TC-U-07: anything not in the table is refused. | PASS | 0.00 |
| unit | test_workflow_and_access::test_refused_transitions[New-New] | TC-U-07: anything not in the table is refused. | PASS | 0.00 |
| unit | test_workflow_and_access::test_refused_transitions[In Progress-New] | TC-U-07: anything not in the table is refused. | PASS | 0.00 |
| unit | test_workflow_and_access::test_refused_transitions[Awaiting Student-New] | TC-U-07: anything not in the table is refused. | PASS | 0.00 |
| unit | test_workflow_and_access::test_refused_transitions[Closed-Awaiting Student] | TC-U-07: anything not in the table is refused. | PASS | 0.00 |
| unit | test_workflow_and_access::test_refused_transitions[Closed-New] | TC-U-07: anything not in the table is refused. | PASS | 0.00 |
| unit | test_workflow_and_access::test_refused_transitions[New-Archived] | TC-U-07: anything not in the table is refused. | PASS | 0.00 |
| unit | test_workflow_and_access::test_refused_transitions[Unknown-In Progress] | TC-U-07: anything not in the table is refused. | PASS | 0.00 |
| unit | test_workflow_and_access::test_every_status_has_a_way_forward_and_categories_match_scenario | TC-U-07: no dead ends, and the six scenario categories exist. | PASS | 0.00 |
| unit | test_workflow_and_access::test_view_rules_for_each_role | TC-U-08: owner student, assigned staff and admins only. | PASS | 0.00 |
| unit | test_workflow_and_access::test_staff_notes_never_for_students | TC-U-08 / T-11 | PASS | 0.00 |
| unit | test_workflow_and_access::test_only_assigned_staff_change_status_or_add_notes | TC-U-08: admins oversee but do not do casework (separation of duties). | PASS | 0.00 |
| unit | test_workflow_and_access::test_reply_rules | TC-U-08: students cannot reply to closed cases; nobody writes to archived cases. | PASS | 0.00 |
| unit | test_workflow_and_access::test_assign_and_archive_are_admin_only | TC-U-08 | PASS | 0.09 |
