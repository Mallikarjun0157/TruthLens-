# TruthLens AI REST API Documentation

Base URL: `http://127.0.0.1:5000` (local) or `https://<your-domain>` (production).

All `/api/audits/*` and `/uploads/*` endpoints require a JWT access token in the header:
```http
Authorization: Bearer <access_token>
```

---

## Health

### `GET /api/health`
Returns backend and MongoDB connectivity status.
* **Response `200`:**
  ```json
  {
    "status": "ok",
    "database": "connected",
    "service": "TruthLens AI Backend",
    "version": "2.0"
  }
  ```

---

## Authentication (`/api/auth`)

### `POST /api/auth/register`
Register a new investigator account.
* **Body:** `{ "name": "Jane Doe", "email": "jane@example.com", "password": "strongpassword" }` (min 8 chars)
* **Responses:** `201 Created`, `400 Bad Request`

### `POST /api/auth/login`
Authenticate and receive a 1-hour JWT access token.
* **Body:** `{ "email": "jane@example.com", "password": "strongpassword" }`
* **Responses:** `200 OK` `{ "access_token": "...", "user": { ... } }`, `401 Unauthorized`

### `GET /api/auth/me`
Get the currently authenticated user profile (JWT required).

### `POST /api/auth/logout`
Client-side logout acknowledgement.

### `POST /api/auth/forgot-password`
Generate a 15-minute password reset token for an account (sends via SMTP if configured; returns `reset_token` in development mode).
* **Body:** `{ "email": "jane@example.com" }`

### `POST /api/auth/reset-password`
Reset an account password using a valid reset token.
* **Body:** `{ "email": "jane@example.com", "token": "...", "new_password": "newstrongpassword" }`

---

## Audits & Verification (`/api/audits`)

### `POST /api/audits`
Create a pending audit for `text`, `url`, `image`, `video`, `audio`, or `document`.
* **JSON Body (`text` / `url`):** `{ "input_type": "text", "content": "..." }`
* **Multipart Form (`image` / `video` / `audio` / `document`):** `input_type`, `media_file` (max 50 MB)
* **Responses:** `201 Created` `{ "audit_id": "...", "status": "pending" }`, `400 Bad Request`, `503 Service Unavailable`

### `POST /api/audits/quick-analyze`
Upload and immediately run full forensic verification (`image`, `video`, `audio`, `document`).
* **Multipart Form:** `media_file` (max 50 MB)
* **Response `200`:** `{ "audit_id", "filename", "input_type", "verdict", "classification", "confidence", "explanation", "media_url", "media_analysis", "provenance" }`

### `POST /api/audits/<audit_id>/verify`
Run `run_audit_investigation` on an existing owned audit.
* **Response `200`:** `{ "message": "Verification completed.", "results": { ... } }`

### `POST /api/audits/<audit_id>/analyze-media`
Run media & provenance inspection on an existing owned media audit.

### `GET /api/audits`
List up to 50 audits belonging to the authenticated user (newest first).

### `GET /api/audits/<audit_id>`
Fetch a specific owned audit (auto-runs verification if still `pending`/`processing`).

### `GET /api/audits/<audit_id>/status`
Poll verification status (`pending`, `processing`, `completed`) and current stage (`extract`, `compare`, `report`).

### `GET /api/audits/<audit_id>/report`
Compile and return the structured investigation report (`summary`, `claims`, `evidence`, `media_analysis`, `provenance`).

### `GET /api/audits/<audit_id>/sources`
Return `source_evidence` citations for an owned audit.

### `GET /api/audits/<audit_id>/timeline`
Return `source_timeline` entries for an owned audit.

### `DELETE /api/audits/<audit_id>`
Delete an owned audit from MongoDB and local storage.

---

## Private Media Access

### `GET /uploads/<filename>`
Stream an uploaded file owned by the authenticated user (JWT required).
