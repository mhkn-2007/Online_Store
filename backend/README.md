# Online Store Backend

## Email verification during registration

Registration is a two-step flow:

1. `POST /api/v1/auth/register` accepts the registration data, hashes the password, stores the pending registration in Redis for 15 minutes, and emails a six-digit verification code.
2. `POST /api/v1/auth/verify-email` accepts the email and code. Only after successful verification is the user inserted into PostgreSQL.

Example request bodies:

```json
{
  "username": "sample-user",
  "email": "user@example.com",
  "password": "a-strong-password",
  "phone": null
}
```

```json
{
  "email": "user@example.com",
  "code": "123456"
}
```

The code expires after 10 minutes and allows at most five failed attempts. Pending registration data expires after 15 minutes. Verification codes are stored as keyed digests, not plaintext. The verification service is purpose-scoped and can be reused by other flows (for example password reset) by using a distinct purpose string.

Configure SMTP in `backend/.env`:

```env
SMTP_HOST=smtp.example.com
SMTP_PORT=587
SMTP_USERNAME=your-smtp-username
SMTP_PASSWORD=your-smtp-password
SMTP_FROM_EMAIL=no-reply@example.com
SMTP_USE_TLS=true
```

Do not commit real SMTP credentials. In production, use your provider's recommended TLS/port settings and a sender address authorized by that provider.
