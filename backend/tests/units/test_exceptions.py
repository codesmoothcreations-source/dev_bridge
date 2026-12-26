"""Unit tests for the AppError tree."""
from __future__ import annotations

from backend.core.exceptions import (
    AppError,
    BadRequestError,
    ConflictError,
    ExecutionUnavailableError,
    ForbiddenError,
    NotFoundError,
    SubscriptionRequiredError,
    TooManyRequestsError,
    UnauthorizedError,
    ValidationError,
)


def test_app_error_defaults():
    e = AppError("boom")
    assert e.status_code == 500
    assert e.code == "internal_error"
    assert e.message == "boom"
    assert e.details == {}


def test_all_subclasses_have_expected_status_and_code():
    cases = [
        (BadRequestError, 400, "bad_request"),
        (UnauthorizedError, 401, "unauthorized"),
        (ForbiddenError, 403, "forbidden"),
        (NotFoundError, 404, "not_found"),
        (ConflictError, 409, "conflict"),
        (ValidationError, 422, "validation_error"),
        (TooManyRequestsError, 429, "too_many_requests"),
        (ExecutionUnavailableError, 503, "execution_unavailable"),
    ]
    for cls, status, code in cases:
        e = cls("msg")
        assert e.status_code == status, f"{cls.__name__} status"
        assert e.code == code, f"{cls.__name__} code"


def test_subscription_required_inherits_403_but_has_own_code():
    e = SubscriptionRequiredError("upgrade needed")
    assert e.status_code == 403
    assert e.code == "subscription_required"


def test_details_defaults_to_empty_dict_not_none():
    e = NotFoundError("nope")
    assert e.details == {}
    assert isinstance(e.details, dict)
    e2 = NotFoundError("nope", details={"id": 42})
    assert e2.details == {"id": 42}