# Architecture
Router -> service -> SQLAlchemy models. Pydantic schemas validate input and output.

## Auth
- Short-lived JWT access cookie, checked against a live session on every request.
- Opaque refresh token, stored hashed and rotated on use. Reuse revokes the session, so the client must allow only one refresh at a time.
- Unsafe requests send `X-CSRF-Token` with the value of the `csrf_token` cookie.
- The frontend must therefore share a site with the API (same host or Nginx proxy).

## Assumptions
- Accounts are invite-only; completing the emailed link verifies the address.
- Role grants are seeded once. Editing them at runtime comes later.

## Real time
- WebSocket: `/api/v1/ws`, authenticated by cookie and Origin. The client sends `{"type":"ping"}` every 25 seconds, plus `typing` and `delivered` events with `conversation_id`.
- Messages are sent over REST with a unique `client_id`, stored, then fanned out through Redis Pub/Sub.
- Pub/Sub does not replay, so the client refetches history after reconnecting.
