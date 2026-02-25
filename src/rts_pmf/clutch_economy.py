from __future__ import annotations

from dataclasses import dataclass


@dataclass
class EconomyState:
    resources: int
    income_per_minute: int
    debt: int = 0
    overclock_active: bool = False


MAX_LOAN_FACTOR = 0.75  # max 75% of one minute income
LOAN_PENALTY_FACTOR = 1.35
OVERCLOCK_COST = 180
OVERCLOCK_DURATION_SEC = 40


@dataclass(frozen=True)
class LoanResult:
    approved: bool
    granted_amount: int
    repayment_amount: int
    reason: str


@dataclass(frozen=True)
class OverclockResult:
    approved: bool
    reason: str


def request_emergency_loan(state: EconomyState, requested_amount: int) -> LoanResult:
    cap = int(state.income_per_minute * MAX_LOAN_FACTOR)
    if requested_amount <= 0:
        return LoanResult(False, 0, 0, "invalid_amount")
    if state.debt > state.income_per_minute:
        return LoanResult(False, 0, 0, "existing_debt_too_high")
    if requested_amount > cap:
        return LoanResult(False, 0, 0, "exceeds_cap")

    repayment = int(requested_amount * LOAN_PENALTY_FACTOR)
    state.resources += requested_amount
    state.debt += repayment
    return LoanResult(True, requested_amount, repayment, "approved")


def activate_overclock(state: EconomyState) -> OverclockResult:
    if state.overclock_active:
        return OverclockResult(False, "already_active")
    if state.resources < OVERCLOCK_COST:
        return OverclockResult(False, "insufficient_resources")

    state.resources -= OVERCLOCK_COST
    state.overclock_active = True
    return OverclockResult(True, "approved")
