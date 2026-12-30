from src.rules.checks import names_match

def test_exact_match():
    assert names_match("Rohan Verma", "Rohan Verma") is True

def test_order_swap():
    assert names_match("Verma Rohan", "Rohan Verma") is True

def test_initial_match():
    assert names_match("R. Verma", "Rohan Verma") is True

def test_real_mismatch():
    assert names_match("Suresh Kumar", "Rohan Verma") is False
