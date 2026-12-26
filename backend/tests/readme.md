to run the test use this command to activate pytest "uv run pytest -v"

# 1. Full test suite
uv run pytest -v
# Expect: 31 passed  (8 from Phase 0 + 23 from Phase 1)
#   — or 27 passed if your Phase 0 delivered tests/test_schema.py with 4 tests

# 2. Phase 0 regression check
uv run pytest tests/unit/test_foundation.py -v
# Expect: 8 passed
#   (If your Phase 0 uses tests/test_schema.py instead, run: uv run pytest tests/test_schema.py -v → 4 passed)


# 0. Create the test database first (once)
# createdb devbridge_test    # or via psql / pgAdmin
# And export TEST_DATABASE_URL for this shell:

<!-- $env:TEST_DATABASE_URL = "postgresql+asyncpg://devbridge:devbridge@localhost:5432/devbridge_test" -->

# 1. Imports
uv run python -c "from backend.modules.auth.service import register, login, refresh, logout, verify_otp, request_password_reset, reset_password; print('service ok')"
uv run python -c "from backend.modules.auth.router import router; print('router ok', len(router.routes), 'routes')"
uv run python -c "from backend.services.email import send_email, send_otp_email, send_password_reset_email; print('email ok')"

# 2. Router mounted — expect exactly 7 auth routes
uv run python -c "
from backend.main import app
paths = sorted(r.path for r in app.routes if hasattr(r, 'path'))
auth = [p for p in paths if '/auth/' in p]
print(f'{len(auth)} auth routes:')
for p in auth: print(' -', p)
assert len(auth) == 7
"

# 3. Unit tests only (no DB) — must pass
uv run pytest tests/units -v
# Expect: 31 + 6 = 37 passed (31 from Phase 0+1, 6 new)

# 4. Full suite (needs TEST_DATABASE_URL)
uv run pytest -v
# Expect: 37 + 17 = 54 passed

# 5. Phase 0+1 regression check
uv run pytest tests/units/test_security.py tests/units/test_exceptions.py tests/units/test_deps.py tests/units/test_main.py tests/units/test_foundation.py -v
# Expect: 31 passed

# 6. Server boots, /docs shows routes
uv run uvicorn backend.main:app --port 8003 &
Start-Sleep 2
curl -s http://localhost:8003/health
curl -s -X POST http://localhost:8003/api/v1/auth/register `
  -H 'Content-Type: application/json' `
  -d '{"email":"demo@example.com","password":"Password123"}'
# Expect: 201, and the OTP appears in uvicorn console

# 7. create_admin
uv run python -m scripts.create_admin --email admin@devbridge.app --password AdminPass123
# Expect: OK: admin created — id=... email=admin@devbridge.app