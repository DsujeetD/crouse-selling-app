# Auth-Gated App Testing Playbook

## Create a test identity and session
Use MongoDB to insert a user with a custom `user_id`, then insert a matching `user_sessions` record containing a future ISO `expires_at` and unique `session_token`.

## Backend checks
- Call `/api/auth/me` with `Authorization: Bearer <session_token>`.
- Confirm project CRUD calls accept the same bearer token.
- Confirm every MongoDB query excludes `_id` from responses.

## Browser checks
- Add the `session_token` as a secure, HTTP-only, SameSite=None cookie on the preview domain.
- Open `/dashboard` and confirm it does not redirect to `/login`.
- Exercise create, generate, publish, export, and delete flows.

## Google OAuth checks
- Google sign-in redirects through `https://auth.emergentagent.com`.
- Callback fragment `#session_id=...` is exchanged by the backend before `/auth/me` runs.
- The callback fragment is removed after success.

## Success indicators
- `/api/auth/me` returns `user_id`, email, name, picture, and provider.
- Protected pages load and CRUD operations work.
- Session expiry and logout both return the user to login.