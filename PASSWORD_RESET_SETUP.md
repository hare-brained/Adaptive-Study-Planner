# Password reset email setup

Password reset links are sent by SMTP. Set these environment variables before
starting the Flask application; do not put account credentials in source
control:

- `SMTP_HOST`: Gmail SMTP hostname (defaults to `smtp.gmail.com`)
- `SMTP_PORT`: Gmail SMTP port (defaults to `587`; other ports are rejected)
- `SMTP_USERNAME` and `SMTP_PASSWORD`: SMTP credentials
- `SMTP_FROM_ADDRESS`: verified sender address (defaults to `SMTP_USERNAME`)
- `PUBLIC_BASE_URL`: required public application URL in production; local
  requests through `localhost` or `127.0.0.1` use the request URL if omitted

For local development, `PUBLIC_BASE_URL` may use `http://localhost` or
`http://127.0.0.1`. The reset link expires after 30 minutes and can only be
used once. Successful reset emails are limited to one per account per minute;
failed delivery attempts can be retried. Gmail delivery always uses STARTTLS
on port `587`.

## Gmail

Use a Google App Password, not your normal Google account password. App
Passwords require 2-Step Verification to be enabled. If your Google Workspace
administrator disables App Passwords, use an approved SMTP relay instead.

Set these in the same PowerShell terminal that starts the Flask app. Replace
the address and app-password placeholders locally; do not paste the app
password into source files or chat:

```powershell
$env:SMTP_HOST = "smtp.gmail.com"
$env:SMTP_PORT = "587"
$env:SMTP_USERNAME = "your-address@gmail.com"
$env:SMTP_PASSWORD = "your-16-character-google-app-password"
$env:SMTP_FROM_ADDRESS = "your-address@gmail.com"
$env:PUBLIC_BASE_URL = "http://127.0.0.1:5000"
.\venv\Scripts\python.exe app.py
```

If Flask is already running, stop it and restart it from this configured
terminal so the process inherits the new environment variables. For a
deployed app, set `PUBLIC_BASE_URL` to its HTTPS address.
