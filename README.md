# Refund Policy Adjudicator

A reusable GenLayer primitive for consumer e-commerce refunds.

A policy publisher registers a merchant's public refund policy page together
with the fallback rules the gate enforces (maximum request window and default
restocking fee). A buyer opens a claim against the policy - order reference,
days since delivery, and item condition. Anyone can trigger adjudication:
validators fetch the merchant page themselves, extract the constrained rules,
and deterministic contract code decides whether the claim is refundable,
partial, or denied.

The merchant's marketing copy is never trusted, and the verdict is not a
prompt result - the extracted rules are pure data and the decision is a pure
function over them.

## Why it needs a judgement layer

A refund verdict depends on what the policy *says*, in prose: how long the
window is, whether opened items carry a fee, which conditions are excluded.
An EVM cannot read the page, and a single oracle would become the party that
decides who gets money back. GenLayer validators each fetch the policy,
extract the same constrained fields, and agree on them; only then does the
deterministic decision tree run.

## Decision policy (`refund-policy-v1`)

The decision tree, in order:

1. **All goods final sale** (`final_sale = yes`) -> `DENIED`. A policy that
   marks only some categories final sale (`final_sale = partial`) is recorded
   as information; the window and condition checks still decide the outcome.
2. `days_after_delivery > request_window_days` -> `DENIED`.
3. Item damaged and the policy does not accept damaged goods -> `DENIED`
   (same for used items).
4. Item opened and the policy requires unopened items:
   - restocking fee >= 100% -> `DENIED`
   - otherwise -> `PARTIAL_REFUND` with `refund_bps = 10000 - fee`
5. Everything else -> `FULL_REFUND` (`refund_bps = 10000`).

Unreadable or contradictory policy pages fail closed to `REVIEW_REQUIRED`,
and an unreadable source only validates when the leader returns the whole
fail-closed payload (all rules `"unknown"`, `consistency == "insufficient"`).

## Fallbacks

When the extractor cannot read a field from the page, the publisher's
registered fallbacks are used: `max_days_to_request` for the window and
`restocking_fee_bps` for the fee. The page always wins when it is readable.

## Contract interface

| Function | Type | Notes |
| --- | --- | --- |
| `register_policy(policy_id, merchant, policy_url, max_days_to_request, restocking_fee_bps)` | write | validates id length, https URL, 1..365 days, 0..10000 bps |
| `open_claim(claim_id, policy_id, buyer, order_ref, days_after_delivery, item_opened, item_damaged, item_used)` | write | permissionless claim registration |
| `decide(claim_id)` | write | runs the consensus read and the deterministic decision tree |
| `withdraw_claim(claim_id)` | write | policy publisher only |
| `get_claim(claim_id)` | view | full claim record including decision, refund and reason |
| `get_policy(policy_id)` | view | policy record plus the last extracted rules |
| `refund_amount(claim_id, purchase_amount_micros)` | view | `amount * refund_bps // 10000` |
| `policy_meta()` | view | frozen version and enum values |

The last extracted rules are persisted on the policy record, so auditors can
see exactly which page text produced each verdict.

## Tests

```bash
python -m pytest tests -q
```

Direct-mode tests mock the web fetch and the LLM call to exercise the full
leader-side state machine: full refund, opened-item partial refund with
`refund_amount` arithmetic, out-of-window denial, damaged/used denial,
all-goods final-sale denial, scoped final-sale non-denial, window and fee
fallbacks when the page omits them, unreadable sources, fail-closed payloads,
rule parsing helpers, duplicate claims and publisher-only withdrawal. The
consensus tests also feed divergent nested rules directly into
`_leader_matches` to prove a validator rejects a leader whose window, fee,
condition flags or final-sale state disagree, rather than only comparing the
top-level consistency string.
