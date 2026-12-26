to run the test use this command to activate pytest "uv run pytest -v"

# 1. Full test suite
uv run pytest -v
# Expect: 31 passed  (8 from Phase 0 + 23 from Phase 1)
#   — or 27 passed if your Phase 0 delivered tests/test_schema.py with 4 tests

# 2. Phase 0 regression check
uv run pytest tests/unit/test_foundation.py -v
# Expect: 8 passed
#   (If your Phase 0 uses tests/test_schema.py instead, run: uv run pytest tests/test_schema.py -v → 4 passed)