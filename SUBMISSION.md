# Portal submission

## Category

Builder -> Intelligent Contract

## Description (English, under 1,000 characters)

Refund Policy Adjudicator is a reusable GenLayer primitive for consumer e-commerce. A policy publisher registers a merchant's public refund page plus fallback rules (max request window, default restocking fee). Buyers open claims - order reference, days after delivery, item condition - and anyone can trigger adjudication. Validators independently fetch the policy page and extract constrained rules (request window, restocking fee, condition exclusions, final sale); consensus compares the nested rules that actually determine the result. Deterministic contract code runs the decision tree: all-goods final sale denies, out-of-window denies, excluded conditions deny, opened items get 10000 minus fee bps, otherwise a full refund. A scoped final-sale rule (only some categories) is recorded as information, not a blanket denial. Unreadable or contradictory pages fail closed to REVIEW_REQUIRED and only validate with the complete fail-closed payload. refund_amount() prices escrow from any claim. Ships source, 17 direct-mode tests including divergent nested rules and a final-sale claim, a policy and a claim example.

## Live evidence

- Repository: https://github.com/Fan-Yu0/refund-policy-adjudicator
- Policy judged: examples/refund-policy.md
- Claim adjudicated: examples/claim.md
- Contract: `0xfc261255773e316aBbd32cd474178376BAfdDD1d`
- Explorer: https://explorer-studio.genlayer.com/address/0xfc261255773e316aBbd32cd474178376BAfdDD1d
- Deploy transaction: `0x4372e3f5ce282989d18139f5d77db5437e365a0bf6903376c252dddf164a2b56`
- Decide transaction: `0x187efa17ec7013f232c512f434ccc3bf70e52258239d39d664aab9aea0b044c0`
- Live result: decision `FULL_REFUND` (1), refund `10000` bps, `refund_amount(1000000) = 1000000`

## Reviewer checklist

- Persistent state across two maps (policies and claims) with clear lifecycles.
- Publisher-only claim withdrawal; permissionless decide.
- Validators independently re-fetch the merchant policy page.
- The LLM extracts constrained rules only; the decision stays deterministic.
- Unreadable or contradictory evidence fails closed to review.
- Last extracted rules persisted for audit; `refund_amount` prices escrow.
- Source, tests and documentation are public.
