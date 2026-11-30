from annalyseos.guard import privacy_check


def test_guard_catches_common_phrasings():
    for msg in ["my ssn is 123456789", "my password is hunter2", "pw: abc123",
                "my student id is M12345678", "SSN 123 45 6789"]:
        assert privacy_check(msg) is not None, msg


def test_guard_allows_normal_messages():
    for msg in ["call the office at 228-555-0100", "I passed my password reset quiz",
                "Module 15 is due at 11:59"]:
        assert privacy_check(msg) is None, msg
