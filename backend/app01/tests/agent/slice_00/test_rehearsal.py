from app01 import permissions


def test_r1_owner_session_is_owner():
    assert permissions.session_owns({"user_id": 3}, 3) is True


def test_r1_other_session_is_not_owner():
    assert permissions.session_owns({"user_id": 4}, 3) is False


def test_r1_anonymous_session_is_not_owner():
    assert permissions.session_owns({}, 3) is False
