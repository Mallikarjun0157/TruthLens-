# TruthLens security patch notes

This patch keeps the existing Flask + HTML/CSS/JavaScript architecture.

## Changes made

- Protected audit list/create/read/delete, report, status, sources, timeline, verification, and media-analysis endpoints with JWT authentication.
- Added audit ownership checks before returning or processing audit details.
- Scoped audit deletion to the authenticated owner.
- Fixed local JSON audit-history filtering so one user cannot see another user's local records.
- Made private uploaded-media retrieval require JWT authentication and verify the stored audit owner.
- Replaced original upload filenames with random UUID filenames.
- Enforced the 50 MB upload limit inside the upload validator.
- Added file-signature checks for supported image, video, audio, PDF, DOCX and legacy DOC formats; text formats reject binary NUL bytes.
- Hardened URL validation against localhost, private/reserved/link-local IPs, embedded credentials and DNS failures.
- Added manual redirect handling for webpage extraction so each redirect target is revalidated.
- Restricted API CORS origins to configured local frontend origins by default.
- Changed debug mode to default off and added production checks for secret keys and debug mode.
- Reduced login access-token lifetime to one hour.
- Added nine unit tests under `backend/tests/`.

## Verification

- Python source compilation passed.
- Nine unit tests passed.
- Full Flask application startup / endpoint integration tests were not run in this environment because Flask is not installed here. Install `backend/requirements.txt` and run the project locally before deployment.

## Remaining security work

- Implement JWT token revocation / server-side logout.
- Add rate limiting, malware scanning, and stronger upload content parsing.
- Pin DNS resolution to the actual outbound connection to mitigate DNS rebinding completely.
- Review all frontend requests to ensure they attach the JWT Authorization header.
- Use HTTPS, managed secrets, and a private object-storage service in production.

Do not deploy this patch publicly until the remaining items and local integration tests are completed.
