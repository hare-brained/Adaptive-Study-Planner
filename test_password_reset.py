import hashlib
import io
import logging
import os
import sqlite3
import smtplib
import tempfile
import unittest
from unittest.mock import MagicMock, patch
from urllib.parse import urlsplit

from werkzeug.security import check_password_hash

import app as application


class PasswordResetTests(unittest.TestCase):
    def setUp(self):
        temporary_database = tempfile.NamedTemporaryFile(delete=False)
        temporary_database.close()
        self.database_path = temporary_database.name
        self.create_database()

        self.client = application.app.test_client()
        original_testing = application.app.config.get("TESTING", False)
        application.app.config["TESTING"] = True
        self.addCleanup(
            application.app.config.__setitem__,
            "TESTING",
            original_testing
        )

        self.environment_patch = patch.dict(os.environ, {
            "SMTP_HOST": "smtp.gmail.com",
            "SMTP_PORT": "587",
            "SMTP_USERNAME": "planner@example.test",
            "SMTP_PASSWORD": "test-only-password",
            "SMTP_FROM_ADDRESS": "planner@example.test",
            "PUBLIC_BASE_URL": "http://localhost:5000"
        })
        self.environment_patch.start()
        self.addCleanup(self.environment_patch.stop)

        self.connection_patch = patch(
            "app.get_connection",
            side_effect=self.get_connection
        )
        self.connection_patch.start()
        self.addCleanup(self.connection_patch.stop)

        self.real_email_sender = application._send_password_reset_email
        self.email_sender = patch("app._send_password_reset_email")
        self.send_email = self.email_sender.start()
        self.addCleanup(self.email_sender.stop)

    def tearDown(self):
        os.unlink(self.database_path)

    def create_database(self):
        connection = sqlite3.connect(self.database_path)
        connection.executescript("""
            CREATE TABLE students (
                student_id INTEGER PRIMARY KEY,
                email TEXT UNIQUE NOT NULL,
                password_hash TEXT NOT NULL
            );
            CREATE TABLE admins (
                admin_id INTEGER PRIMARY KEY,
                email TEXT UNIQUE NOT NULL,
                password_hash TEXT NOT NULL
            );
            INSERT INTO students VALUES (1, 'student@example.test', 'old-student');
            INSERT INTO admins VALUES (2, 'admin@example.test', 'old-admin');
        """)
        connection.commit()
        connection.close()

    def get_connection(self):
        return sqlite3.connect(self.database_path)

    def scalar(self, query, parameters=()):
        connection = self.get_connection()
        try:
            return connection.execute(query, parameters).fetchone()[0]
        finally:
            connection.close()

    def request_reset(self, account_role, email):
        return self.client.post(
            "/forgot-password",
            data={"account_role": account_role, "email": email}
        )

    def test_login_links_to_student_and_admin_recovery(self):
        response = self.client.get("/login")

        self.assertEqual(response.status_code, 200)
        self.assertIn(b"Forgot your password?", response.data)

        response = self.client.get("/forgot-password")

        self.assertEqual(response.status_code, 200)
        self.assertIn(b"Student", response.data)
        self.assertIn(b"Admin", response.data)

    def test_student_and_admin_can_reset_password_from_email_link(self):
        accounts = (
            ("student", "student@example.test", "students", "student_id"),
            ("admin", "admin@example.test", "admins", "admin_id")
        )

        for account_role, email, table, id_column in accounts:
            with self.subTest(account_role=account_role):
                response = self.request_reset(account_role, email)
                self.assertEqual(response.status_code, 200)
                self.assertIn(
                    b"If an account matches and email delivery is available",
                    response.data
                )

                reset_url = self.send_email.call_args.args[1]
                reset_path = urlsplit(reset_url).path
                self.assertEqual(
                    self.client.get(reset_path).status_code,
                    200
                )

                response = self.client.post(
                    reset_path,
                    data={
                        "password": "new-password-123",
                        "confirm_password": "new-password-123"
                    }
                )
                self.assertEqual(response.status_code, 302)
                password_hash = self.scalar(
                    f"SELECT password_hash FROM {table} WHERE {id_column} = ?",
                    (1 if account_role == "student" else 2,)
                )
                self.assertTrue(
                    check_password_hash(password_hash, "new-password-123")
                )
                self.assertEqual(self.client.get(reset_path).status_code, 400)

    def test_unknown_email_does_not_disclose_account_existence(self):
        known_response = self.request_reset("student", "student@example.test")
        unknown_response = self.request_reset("student", "missing@example.test")

        self.assertEqual(known_response.status_code, 200)
        self.assertEqual(unknown_response.status_code, 200)
        self.assertIn(
            b"If an account matches and email delivery is available",
            known_response.data
        )
        self.assertIn(
            b"If an account matches and email delivery is available",
            unknown_response.data
        )
        self.send_email.assert_called_once()

    def test_reset_email_is_rate_limited_per_account(self):
        first_response = self.request_reset("student", "student@example.test")
        second_response = self.request_reset("student", "student@example.test")

        self.assertEqual(first_response.status_code, 200)
        self.assertEqual(second_response.status_code, 200)
        self.send_email.assert_called_once()

    def test_missing_email_configuration_is_reported(self):
        with patch.dict(os.environ, {}, clear=True):
            with self.assertLogs(application.app.logger, level="ERROR") as logs:
                response = self.request_reset("admin", "admin@example.test")

        self.assertEqual(response.status_code, 503)
        self.assertIn(b"Password reset email is not configured", response.data)
        self.assertIn("SMTP_USERNAME", "\n".join(logs.output))
        self.assertIn("SMTP_PASSWORD", "\n".join(logs.output))
        self.send_email.assert_not_called()

    def test_local_gmail_settings_do_not_require_extra_url_or_sender_vars(self):
        with patch.dict(os.environ, {
            "SMTP_USERNAME": "planner@gmail.com",
            "SMTP_PASSWORD": "test-only-password"
        }, clear=True):
            response = self.client.post(
                "/forgot-password",
                data={
                    "account_role": "student",
                    "email": "student@example.test"
                },
                base_url="http://127.0.0.1:5000"
            )

        self.assertEqual(response.status_code, 200)
        self.send_email.assert_called_once()
        reset_url = self.send_email.call_args.args[1]
        settings = self.send_email.call_args.args[2]
        self.assertTrue(reset_url.startswith("http://127.0.0.1:5000/"))
        self.assertEqual(settings["from_address"], "planner@gmail.com")
        self.assertEqual(
            settings["from_address_source"],
            "SMTP_USERNAME fallback"
        )
        self.assertEqual(settings["host"], "smtp.gmail.com")
        self.assertEqual(settings["port"], 587)

    def test_non_gmail_host_and_wrong_port_are_rejected(self):
        cases = (
            ({"SMTP_HOST": "mail.example.test"}, "SMTP_HOST must be smtp.gmail.com"),
            ({"SMTP_PORT": "465"}, "Gmail requires STARTTLS on port 587")
        )

        for override, expected_log in cases:
            with self.subTest(override=override):
                with patch.dict(os.environ, override):
                    with self.assertLogs(
                        application.app.logger,
                        level="ERROR"
                    ) as logs:
                        response = self.request_reset(
                            "student",
                            "student@example.test"
                        )

                self.assertEqual(response.status_code, 503)
                self.assertIn(expected_log, "\n".join(logs.output))
                self.send_email.assert_not_called()

    def test_smtp_sender_uses_starttls_and_authenticates(self):
        smtp_connection = MagicMock()
        smtp_connection.__enter__.return_value = smtp_connection
        settings = {
            "host": "smtp.gmail.com",
            "port": 587,
            "username": "planner@gmail.com",
            "password": "test-only-password",
            "from_address": "planner@gmail.com",
            "from_address_source": "SMTP_FROM_ADDRESS"
        }

        with patch(
            "app.smtplib.SMTP",
            return_value=smtp_connection
        ) as smtp_factory, self.assertLogs(
            application.app.logger,
            level="WARNING"
        ) as logs:
            self.real_email_sender(
                "student@example.test",
                "http://127.0.0.1:5000/reset-password/test-token",
                settings,
                "smtp-test"
            )

        smtp_factory.assert_called_once_with(
            "smtp.gmail.com",
            587,
            timeout=20
        )
        smtp_connection.ehlo.assert_called()
        smtp_connection.starttls.assert_called_once()
        smtp_connection.login.assert_called_once_with(
            "planner@gmail.com",
            "test-only-password"
        )
        sent_message = smtp_connection.send_message.call_args.args[0]
        self.assertEqual(sent_message["To"], "student@example.test")
        self.assertIn(
            "/reset-password/test-token",
            sent_message.get_content()
        )
        log_output = "\n".join(logs.output)
        self.assertIn("SMTP connection established", log_output)
        self.assertIn("STARTTLS established", log_output)
        self.assertIn("SMTP authentication succeeded", log_output)
        self.assertIn("SMTP accepted the message", log_output)
        self.assertIn("message sender selected from SMTP_FROM_ADDRESS", log_output)
        self.assertIn("recipient selected from matched account record", log_output)
        self.assertNotIn("student@example.test", log_output)
        self.assertNotIn("planner@gmail.com", log_output)
        self.assertNotIn("test-only-password", log_output)

    def test_smtp_recipient_refusal_is_logged_without_address(self):
        smtp_connection = MagicMock()
        smtp_connection.__enter__.return_value = smtp_connection
        smtp_connection.send_message.return_value = {
            "student@example.test": (550, b"recipient rejected")
        }
        settings = {
            "host": "smtp.gmail.com",
            "port": 587,
            "username": "planner@gmail.com",
            "password": "test-only-password",
            "from_address": "planner@gmail.com",
            "from_address_source": "SMTP_USERNAME fallback"
        }

        with patch(
            "app.smtplib.SMTP",
            return_value=smtp_connection
        ), self.assertLogs(application.app.logger, level="ERROR") as logs:
            with self.assertRaises(smtplib.SMTPRecipientsRefused):
                self.real_email_sender(
                    "student@example.test",
                    "http://127.0.0.1:5000/reset-password/test-token",
                    settings,
                    "smtp-refused"
                )

        log_output = "\n".join(logs.output)
        self.assertIn("SMTP refused 1 recipient(s)", log_output)
        self.assertNotIn("student@example.test", log_output)
        self.assertNotIn("planner@gmail.com", log_output)
        self.assertNotIn("recipient rejected", log_output)

    def test_route_diagnostics_trace_request_without_sensitive_data(self):
        with self.assertLogs(
            application.app.logger,
            level="WARNING"
        ) as logs:
            self.request_reset("student", "student@example.test")

        log_output = "\n".join(logs.output)
        self.assertIn("POST /forgot-password entered", log_output)
        self.assertIn("SMTP configuration validated", log_output)
        self.assertIn("account lookup for student: found", log_output)
        self.assertIn("calling email sender", log_output)
        self.assertIn("email sender completed", log_output)
        self.assertNotIn("student@example.test", log_output)
        self.assertNotIn("planner@example.test", log_output)
        self.assertNotIn("test-only-password", log_output)

        reset_url = self.send_email.call_args.args[1]
        reset_token = urlsplit(reset_url).path.rsplit("/", 1)[1]
        self.assertNotIn(reset_token, log_output)

    def test_runtime_diagnostics_write_to_server_console(self):
        output = io.StringIO()
        handler = logging.StreamHandler(output)
        handler.setLevel(logging.WARNING)
        with patch.object(application.app.logger, "handlers", [handler]):
            with patch.object(application.app.logger, "propagate", False):
                application._password_reset_log(
                    "console-test",
                    "warning",
                    "SMTP connection established."
                )

        self.assertIn("Password reset diagnostic console-test", output.getvalue())
        self.assertIn("SMTP connection established", output.getvalue())

    def test_delivery_failure_does_not_leave_an_active_token(self):
        self.send_email.side_effect = smtplib.SMTPException("mail unavailable")

        with self.assertLogs(application.app.logger, level="ERROR"):
            response = self.request_reset("admin", "admin@example.test")

        self.assertEqual(response.status_code, 200)
        self.assertIn(
            b"If an account matches and email delivery is available",
            response.data
        )
        self.assertEqual(
            self.scalar("SELECT COUNT(*) FROM password_reset_tokens"),
            0
        )

    def test_smtp_authentication_failure_is_sanitized_and_retryable(self):
        self.send_email.side_effect = smtplib.SMTPAuthenticationError(
            535,
            b"Username and Password not accepted"
        )

        with self.assertLogs(application.app.logger, level="WARNING") as logs:
            first_response = self.request_reset(
                "admin",
                "admin@example.test"
            )
            second_response = self.request_reset(
                "admin",
                "admin@example.test"
            )

        self.assertEqual(first_response.status_code, 200)
        self.assertEqual(second_response.status_code, 200)
        self.assertEqual(self.send_email.call_count, 2)
        log_output = "\n".join(logs.output)
        self.assertEqual(
            log_output.count("email delivery failed"),
            2
        )
        self.assertEqual(
            log_output.count("SMTPAuthenticationError"),
            2
        )
        self.assertNotIn("test-only-password", log_output)
        self.assertEqual(
            self.scalar("SELECT COUNT(*) FROM password_reset_tokens"),
            0
        )

    def test_expired_reset_link_is_rejected(self):
        self.request_reset("student", "student@example.test")
        reset_url = self.send_email.call_args.args[1]
        reset_path = urlsplit(reset_url).path
        token = reset_path.rsplit("/", 1)[1]
        token_hash = hashlib.sha256(token.encode("utf-8")).hexdigest()

        connection = self.get_connection()
        connection.execute(
            "UPDATE password_reset_tokens SET expires_at = 0 WHERE token_hash = ?",
            (token_hash,)
        )
        connection.commit()
        connection.close()

        response = self.client.get(reset_path)

        self.assertEqual(response.status_code, 400)
        self.assertIn(b"invalid or has expired", response.data)


if __name__ == "__main__":
    unittest.main()
