from agent_exec.router import Intent


def test_known_intent_routes_to_its_action(router):
    route = router.route(Intent("comment_on_incident", 0.93, {"sys_id": "a", "text": "hi"}))
    assert route.action == "incident.add_comment"


def test_unknown_intent_goes_to_a_human(router):
    route = router.route(Intent("delete_everything", 0.99))
    assert route.action is None and "no action" in route.reason


def test_low_confidence_goes_to_a_human(router):
    route = router.route(Intent("close_incident", 0.41, {"sys_id": "a", "close_code": "x", "close_notes": "y"}))
    assert route.action is None and "confidence" in route.reason


def test_missing_parameters_go_to_a_human_instead_of_failing_downstream(router):
    route = router.route(Intent("close_incident", 0.95, {"sys_id": "a"}))
    assert route.action is None and route.reason == "missing parameters: close_code, close_notes"
