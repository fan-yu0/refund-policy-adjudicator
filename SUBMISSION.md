# Portal submission

## Category

Builder -> Intelligent Contract

## Description (English, under 1,000 characters)

Refund Policy Adjudicator is a reusable GenLayer primitive for consumer e-commerce. A policy publisher registers a merchant's public refund page plus fallback rules (max request window, default restocking fee). Buyers open claims - order reference, days after delivery, item condition - and anyone can trigger adjudication. Validators independently fetch the policy page and extract constrained rules (request window, restocking fee, condition exclusions, final sale); consensus compares the nested rules that actually determine the result. Deterministic contract code runs the decision tree: all-goods final sale denies, out-of-window denies, excluded conditions deny, opened items get 10000 minus fee bps, otherwise a full refund. A scoped final-sale rule (only some categories) is recorded as information, not a blanket denial. Unreadable or contradictory pages fail closed to REVIEW_REQUIRED and only validate with the complete fail-closed payload. refund_amount() prices escrow from any claim. Ships source, 17 direct-mode tests including divergent nested rules and a final-sale claim, a policy and a claim example.

## Live evidence

- Repository: https://github.com/Fan-Yu0/refund-policy-adjudicator
- Policy judged: examples/refund-policy.md
- Claim adjudicated: examples/claim.md
- Contract: `0xCF25aBF93Bb45a72974B41078981F06bE94c5CF3`
- Explorer: https://explorer-studio.genlayer.com/address/0xCF25aBF93Bb45a72974B41078981F06bE94c5CF3
- Deploy transaction: `0x81ae6ff6107f5dceca33908db2445dbc537eb7609353f9ebbc5d7dfa045ba2a4`
- Register transaction: `0xadc6b36398a117a4944134d3006f3f2ed655a4de0449db2a7b2938a4fe820aad`
- Claim transaction: `0x98792579f7fe5eda3730c54cc5d53d92dabddc506b43016788aa5252b95965f4`
- Decide transaction: `0xec2535d2d6e3352cc268910d0a2c464aba86e0f9d8886a40d078776806d05b1a`
- Live result: decision `FULL_REFUND` (1), refund `10000` bps, extracted `final_sale = partial`, `refund_amount(1000000) = 1000000`

## Reviewer checklist

- Persistent state across two maps (policies and claims) with clear lifecycles.
- Publisher-only claim withdrawal; permissionless decide.
- Validators independently re-fetch the merchant policy page.
- The LLM extracts constrained rules only; the decision stays deterministic.
- Unreadable or contradictory evidence fails closed to review.
- Last extracted rules persisted for audit; `refund_amount` prices escrow.
- Source, tests and documentation are public.
