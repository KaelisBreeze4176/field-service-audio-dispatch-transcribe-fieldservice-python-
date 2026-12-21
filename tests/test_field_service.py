from src.field_service import decide_follow_up


def test_unsafe_transcript_escalates_the_work_order():
    status, follow_up = decide_follow_up("There is a leak near the live panel; the area is unsafe.")

    assert status == "escalate"
    assert "supervisor" in follow_up.lower()

