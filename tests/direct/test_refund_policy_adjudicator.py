import json

CLAIM_A = "clm-open"
CLAIM_B = "clm-window-out"
CLAIM_C = "clm-damaged"
CLAIM_D = "clm-final"
CLAIM_E = "clm-unused"
POLICY = "acme-returns"
URL = "https://merchant.example.com/returns"

BODY = (
    "Acme returns policy. Customers may request a refund within 30 days of "
    "delivery. Items must be unopened in original packaging; opened items "
    "are accepted with a 15% restocking fee. Damaged goods are not eligible. "
    "Gift cards are final sale. Contact support@merchant.example.com."
)


def _mock(vm, body=BODY, finding=None):
    vm.mock_web(r".*merchant\.example\.com/returns.*", {"status": 200, "body": body})
    if finding is not None:
        vm.mock_llm(r".*REFUND POLICY SCREEN.*", json.dumps(finding))


def _finding():
    return {
        "rules": {
            "request_window_days": "30 days",
            "restocking_fee_pct": "15%",
            "requires_unopened": "yes",
            "accepts_damaged": "no",
            "accepts_used": "no",
            "final_sale": "partial",
        },
        "consistency": "consistent",
        "summary": "30-day window, 15% restocking on opened items.",
    }


def _register(contract, vm, publisher, max_days=30, fee=0):
    vm.sender = publisher
    contract.register_policy(POLICY, "Acme", URL, max_days, fee)


def _claim(contract, vm, publisher, claim_id, days, opened=False, damaged=False, used=False):
    vm.sender = publisher
    contract.open_claim(claim_id, POLICY, "Dana", "ORD-1", days, opened, damaged, used)


def test_unopened_in_window_is_full_refund(direct_vm, direct_deploy, direct_alice):
    contract = direct_deploy("contracts/refund_policy_adjudicator.py")
    _register(contract, direct_vm, direct_alice)
    _claim(contract, direct_vm, direct_alice, CLAIM_A, 10)
    _mock(direct_vm, finding=_finding())

    contract.decide(CLAIM_A)

    result = contract.get_claim(CLAIM_A)
    assert result["decision"] == 1
    assert result["refund_bps"] == 10000
    policy = contract.get_policy(POLICY)
    assert policy["rules"]["request_window_days"] == "30 days"
    assert policy["state"] == 1


def test_opened_item_within_window_is_partial(direct_vm, direct_deploy, direct_alice):
    contract = direct_deploy("contracts/refund_policy_adjudicator.py")
    _register(contract, direct_vm, direct_alice)
    _claim(contract, direct_vm, direct_alice, CLAIM_A, 10, opened=True)
    _mock(direct_vm, finding=_finding())

    contract.decide(CLAIM_A)

    result = contract.get_claim(CLAIM_A)
    assert result["decision"] == 2
    assert result["refund_bps"] == 8500
    assert contract.refund_amount(CLAIM_A, 1000000) == 850000


def test_outside_window_is_denied(direct_vm, direct_deploy, direct_alice):
    contract = direct_deploy("contracts/refund_policy_adjudicator.py")
    _register(contract, direct_vm, direct_alice)
    _claim(contract, direct_vm, direct_alice, CLAIM_B, 31)
    _mock(direct_vm, finding=_finding())

    contract.decide(CLAIM_B)

    result = contract.get_claim(CLAIM_B)
    assert result["decision"] == 3
    assert result["refund_bps"] == 0
    assert "30-day window" in result["reason"]


def test_damaged_item_is_denied(direct_vm, direct_deploy, direct_alice):
    contract = direct_deploy("contracts/refund_policy_adjudicator.py")
    _register(contract, direct_vm, direct_alice)
    _claim(contract, direct_vm, direct_alice, CLAIM_C, 5, damaged=True)
    _mock(direct_vm, finding=_finding())

    contract.decide(CLAIM_C)

    result = contract.get_claim(CLAIM_C)
    assert result["decision"] == 3
    assert result["refund_bps"] == 0


def test_used_item_is_denied(direct_vm, direct_deploy, direct_alice):
    contract = direct_deploy("contracts/refund_policy_adjudicator.py")
    _register(contract, direct_vm, direct_alice)
    _claim(contract, direct_vm, direct_alice, CLAIM_E, 5, used=True)
    _mock(direct_vm, finding=_finding())

    contract.decide(CLAIM_E)

    result = contract.get_claim(CLAIM_E)
    assert result["decision"] == 3


def test_window_falls_back_to_publisher_when_unknown(direct_vm, direct_deploy, direct_alice):
    contract = direct_deploy("contracts/refund_policy_adjudicator.py")
    _register(contract, direct_vm, direct_alice, max_days=45)
    _claim(contract, direct_vm, direct_alice, CLAIM_A, 40)
    finding = _finding()
    finding["rules"]["request_window_days"] = "unknown"
    _mock(direct_vm, finding=finding)

    contract.decide(CLAIM_A)

    result = contract.get_claim(CLAIM_A)
    assert result["decision"] == 1
    assert result["refund_bps"] == 10000


def test_fee_falls_back_to_publisher_when_unknown(direct_vm, direct_deploy, direct_alice):
    contract = direct_deploy("contracts/refund_policy_adjudicator.py")
    _register(contract, direct_vm, direct_alice, fee=2000)
    _claim(contract, direct_vm, direct_alice, CLAIM_A, 5, opened=True)
    finding = _finding()
    finding["rules"]["restocking_fee_pct"] = "unknown"
    _mock(direct_vm, finding=finding)

    contract.decide(CLAIM_A)

    result = contract.get_claim(CLAIM_A)
    assert result["decision"] == 2
    assert result["refund_bps"] == 8000


def test_partial_final_sale_rule_is_recorded_but_not_a_blanket_denial(
    direct_vm, direct_deploy, direct_alice
):
    """A policy that only marks some categories final sale must not deny every
    claim; the window and condition rules still decide the outcome."""
    contract = direct_deploy("contracts/refund_policy_adjudicator.py")
    _register(contract, direct_vm, direct_alice)
    _claim(contract, direct_vm, direct_alice, CLAIM_D, 5)
    _mock(direct_vm, finding=_finding())

    contract.decide(CLAIM_D)

    result = contract.get_claim(CLAIM_D)
    assert result["decision"] == 1
    policy = contract.get_policy(POLICY)
    assert policy["rules"]["final_sale"] == "partial"


def test_all_sales_final_is_denied(direct_vm, direct_deploy, direct_alice):
    """When the extracted final-sale rule covers all goods, it is applied to
    the result instead of being recorded as decoration."""
    contract = direct_deploy("contracts/refund_policy_adjudicator.py")
    _register(contract, direct_vm, direct_alice)
    _claim(contract, direct_vm, direct_alice, CLAIM_D, 5)
    finding = _finding()
    finding["rules"]["final_sale"] = "yes"
    _mock(direct_vm, finding=finding)

    contract.decide(CLAIM_D)

    result = contract.get_claim(CLAIM_D)
    assert result["decision"] == 3
    assert result["refund_bps"] == 0
    assert "all sales final" in result["reason"]
    assert contract.refund_amount(CLAIM_D, 1000000) == 0


def test_divergent_nested_rules_are_rejected(direct_deploy):
    """Validators must compare the nested rules, not the top-level shape.

    The previous comparison read top-level keys that never existed on the
    parsed payload, so every rule key compared as ``None`` and only the
    consistency string was checked.
    """
    contract = direct_deploy("contracts/refund_policy_adjudicator.py")
    leader = _finding()
    own = _finding()

    assert contract._leader_matches(leader, own, 30, 0) is True

    own["rules"]["restocking_fee_pct"] = "25%"
    assert contract._leader_matches(leader, own, 30, 0) is False

    own = _finding()
    own["rules"]["request_window_days"] = "14 days"
    assert contract._leader_matches(leader, own, 30, 0) is False

    own = _finding()
    own["rules"]["final_sale"] = "yes"
    assert contract._leader_matches(leader, own, 30, 0) is False


def test_divergent_condition_flags_are_rejected(direct_deploy):
    contract = direct_deploy("contracts/refund_policy_adjudicator.py")
    leader = _finding()
    own = _finding()
    own["rules"]["accepts_damaged"] = "yes"
    assert contract._leader_matches(leader, own, 30, 0) is False


def test_final_sale_state_parsing(direct_deploy):
    contract = direct_deploy("contracts/refund_policy_adjudicator.py")
    assert contract._final_sale_state("yes") == "all"
    assert contract._final_sale_state("all items") == "all"
    assert contract._final_sale_state("partial") == "partial"
    assert contract._final_sale_state("only gift cards") == "partial"
    assert contract._final_sale_state("no") == "none"
    assert contract._final_sale_state("none") == "none"
    assert contract._final_sale_state("unknown") == "unknown"


def test_unreadable_policy_needs_review(direct_vm, direct_deploy, direct_alice):
    contract = direct_deploy("contracts/refund_policy_adjudicator.py")
    _register(contract, direct_vm, direct_alice)
    _claim(contract, direct_vm, direct_alice, CLAIM_A, 5)
    direct_vm.mock_web(r".*merchant\.example\.com.*", {"status": 500, "body": ""})

    contract.decide(CLAIM_A)

    result = contract.get_claim(CLAIM_A)
    assert result["decision"] == 4
    assert result["refund_bps"] == 0


def test_fail_closed_leader_requires_unknown_fields(direct_deploy):
    contract = direct_deploy("contracts/refund_policy_adjudicator.py")
    good = {
        "rules": {"request_window_days": "unknown", "restocking_fee_pct": "unknown"},
        "consistency": "insufficient",
    }
    assert contract._is_fail_closed(good) is True
    assert contract._is_fail_closed(
        {"rules": {"request_window_days": "30 days", "restocking_fee_pct": "unknown"},
         "consistency": "insufficient"}
    ) is False
    assert contract._is_fail_closed(
        {"rules": {"request_window_days": "unknown", "restocking_fee_pct": "unknown"},
         "consistency": "consistent"}
    ) is False
    assert contract._is_fail_closed("garbage") is False


def test_rule_parsing_helpers(direct_deploy):
    contract = direct_deploy("contracts/refund_policy_adjudicator.py")
    assert contract._rule_days("30 days") == 30
    assert contract._rule_days("14-day window") == 14
    assert contract._rule_days("unknown") == -1
    assert contract._rule_bps("15%", 0) == 1500
    assert contract._rule_bps("none", 0) == 0
    assert contract._rule_bps("unknown", 2500) == 2500
    assert contract._rule_flag("yes") is True
    assert contract._rule_flag("no") is False


def test_duplicate_claim_is_rejected(direct_vm, direct_deploy, direct_alice):
    contract = direct_deploy("contracts/refund_policy_adjudicator.py")
    _register(contract, direct_vm, direct_alice)
    _claim(contract, direct_vm, direct_alice, CLAIM_A, 5)
    try:
        _claim(contract, direct_vm, direct_alice, CLAIM_A, 5)
        raised = False
    except Exception:
        raised = True
    assert raised is True


def test_only_publisher_can_withdraw_claim(direct_vm, direct_deploy, direct_alice, direct_bob):
    contract = direct_deploy("contracts/refund_policy_adjudicator.py")
    _register(contract, direct_vm, direct_alice)
    _claim(contract, direct_vm, direct_alice, CLAIM_A, 5)
    direct_vm.sender = direct_bob
    try:
        contract.withdraw_claim(CLAIM_A)
        raised = False
    except Exception:
        raised = True
    assert raised is True
