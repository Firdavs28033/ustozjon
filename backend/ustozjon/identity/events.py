"""Topics published by the identity module (payloads contain IDs only):

- user.registered, consent.withdrawn
- identity.account_locked {user_id, kind}
- identity.guardian_invite_accepted {primary_parent_user_id, student_user_id, link_public_id}
- identity.guardian_link_approved {guardian_user_id, student_user_id}
- identity.data_export_ready {parent_user_id, request_public_id}
- identity.deletion_scheduled {parent_user_id, request_public_id, scheduled_for, student_user_id}
- identity.deletion_cancelled {parent_user_id, request_public_id}
- identity.children_suspended {parent_user_id, count}
"""
