# Guide Plan: bootstrap: default curl | bash install fails — no published release is signed

Main plan: [plan.md](plan.md)

## Shared contracts

Relies on, from [plan.md](plan.md#shared-contracts): the bootstrap 404 message.

## Implementation Steps

### Step 1 — Install guide error message
In `docs/guides/install.md`, next to the existing `could not download the signature <url>.sig (HTTP <status>)` message (around line 205), add the HTTP 404 variant with its hint. Explain that a 404 usually means the release predates signing, and link to the existing "Installing an unsigned release" section.

## Files to Change
- `docs/guides/install.md` — 404 hint message and explanation.
