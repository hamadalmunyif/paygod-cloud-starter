# PayGod Release

PayGod Release checks declared commercial acceptance evidence before payment release. This sandbox uses synthetic server-owned fixtures only.

## Try the product
See [the preview](release-preview/index.html). POST `/api/release/check` with `{"fixture_id":"missing-acceptance"}` or `{"fixture_id":"complete"}`. Missing acceptance is withheld before execution. Complete synthetic evidence yields a research-only denial and a downloadable evidence bundle. No payment authority or settlement.

## Verification
The bundle contains the receipt, evidence files, source and input. The pinned verifier checks integrity; issuer authenticity, independent time and replay are not established. The receipt pin is producer supplied.

## Status
Sandbox prototype; no live external integrations. [HTTP and mutation tests](https://github.com/hamadalmunyif/paygod-cloud-starter/actions/runs/48508774668) cover the earlier API and bundle implementation. Browser and deployment review remain pending.
