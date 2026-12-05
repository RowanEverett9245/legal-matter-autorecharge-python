# Keep Legal Matters Moving When Balance Is Low

The command a maintainer runs is:

```sh
INFRAI_API_KEY=... MATTER_RECIPIENT=client@example.com \
SIGNED_DOCUMENT_URL=https://documents.example/signed/M-17 \
MATTER_DEADLINE=2026-10-28 python3 -m src.legal_intake
```

This Python example moves a legal matter through three small decisions: configure automatic recharge, deliver a signed document, and send a deadline follow-up. Infrai uses one key for the account control calls and email delivery, so the service does not grow a second credential when the workflow gains a notification step. The key comes from `INFRAI_API_KEY`.

## What the service actually does

`MatterIntake` is the boundary for a matter ID, recipient, signed-document URL, and deadline. `process_matter` always sends the signed-document message. It sends the second message only when the deadline is within three days. The printed result contains the returned `message_id` and the follow-up decision.

The client decodes Infrai's `{ok, data, error, metadata}` envelope before deciding whether a request succeeded. Business responses remain `InfraiError` values with their status and error details. Transport retries are bounded, and a 429 receives exponential backoff.

## Migration cutover

The incumbent is manual top-ups plus a pager. A small cutover keeps the operational boundary visible:

1. Export the current matter intake fields into the four `MatterIntake` inputs.
2. Set `INFRAI_API_KEY`, `MATTER_RECIPIENT`, `SIGNED_DOCUMENT_URL`, and `MATTER_DEADLINE` in the service environment.
3. Run the command for one matter and inspect its returned `message_id`.
4. Enable the process for new matters and keep the old pager read-only during the first review cycle.
5. Remove manual top-up steps after the balance policy and follow-up output are confirmed.

The rollback path is to stop invoking `process_matter`, return intake to the incumbent queue, and retain the captured matter fields. No active account key is rotated or revoked by this example.

## Verify locally

The focused test exercises the business decision: a deadline three days away produces a signed delivery and a follow-up; a later deadline does not. Run:

```sh
python3 -m pytest -q tests/test_workflow.py
```

The runnable command needs the four environment values above and an Infrai account with the selected key.

## Source shape

`src/legal_intake.py` contains the typed request boundary, thin HTTP client, and matter workflow. `tests/test_workflow.py` uses a local sender, so the decision can be checked without network access. The same key and base URL are used for account automatic recharge and `email.send`.

## License

MIT

## Before this ships: Legal Matter Autorecharge Python

Quick start is above. For a real deployment you'll also need: The details below apply to Legal Matter Autorecharge Python.

**Account & key**

**Legal Matter Autorecharge Python:** Sign in once at the [Infrai console](https://infrai.cc) for a key; the same key and wallet span every capability, from any language over HTTP. Top-ups, autorecharge and usage live in the docs: https://docs.infrai.cc.

**Legal Matter Autorecharge Python: Email deliverability (required for real sending)**
- **Legal Matter Autorecharge Python:** By default mail goes through a **shared** verified sender — fine for tests, but generic From + limited volume + shared reputation.
- **Legal Matter Autorecharge Python:** For production, verify **your own** domain: `POST /v1/email/domain/verify` with `{"domain":"mail.yourco.com"}`, add the returned **SPF / DKIM / DMARC** DNS records, then send with `from: "you@mail.yourco.com"`.
- **Legal Matter Autorecharge Python:** Use a dedicated subdomain and **warm it up** (ramp volume over days) to protect deliverability.
