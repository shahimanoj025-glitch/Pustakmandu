"""Arati: Borrow/Return/Fine boundary tests using the actual 14-day / 5-DKK policy."""
from datetime import date, timedelta
import pytest
from project.services import (DomainError, LOAN_DAYS, FINE_PER_DAY_DKK,
                              overdue_days, fine_amount, positive_int, optional_int)
from project.domain import FineManagement

BORROWED=date(2026,1,1)

@pytest.mark.parametrize('days_after_borrow,expected_days,expected_fine', [
    (0,0,0),(1,0,0),(13,0,0),(14,0,0),(15,1,5),
    (16,2,10),(30,16,80),(100,86,430)])
def test_return_day_boundary(days_after_borrow,expected_days,expected_fine):
    returned=BORROWED+timedelta(days=days_after_borrow)
    assert overdue_days(BORROWED,returned)==expected_days
    assert fine_amount(BORROWED,returned)==expected_fine
    assert FineManagement.calculate_amount(BORROWED,returned)==expected_fine

@pytest.mark.parametrize('n,valid', [(-2147483648,False),(-1,False),(0,False),
                                    (1,True),(2,True),(100,True),(2147483647,True)])
def test_positive_loan_identifier_boundaries(n,valid):
    if valid: assert positive_int(n,'Loan ID')==n
    else:
        with pytest.raises(DomainError): positive_int(n,'Loan ID')

@pytest.mark.parametrize('value', [1.5,'1.5','abc','',None,True,False])
def test_invalid_positive_identifiers(value):
    with pytest.raises(DomainError): positive_int(value,'Loan ID')

@pytest.mark.parametrize('n,valid', [(-1,False),(0,True),(1,True),(2,True)])
def test_nonnegative_amount_integer_boundaries(n,valid):
    if valid: assert positive_int(n,'Amount',allow_zero=True)==n
    else:
        with pytest.raises(DomainError): positive_int(n,'Amount',allow_zero=True)

@pytest.mark.parametrize('value', [None,''])
def test_optional_reference_can_be_omitted(value):
    assert optional_int(value,'Reference ID') is None

@pytest.mark.parametrize('value', [0,-1,'abc',1.25,True])
def test_invalid_optional_reference(value):
    with pytest.raises(DomainError): optional_int(value,'Reference ID')

@pytest.mark.parametrize('date_value', ['',None,123,'2026-02-30','not-a-date'])
def test_invalid_loan_dates(date_value):
    with pytest.raises(DomainError): overdue_days(date_value,BORROWED)

def test_due_date_is_exactly_14_days():
    assert LOAN_DAYS==14
    assert FINE_PER_DAY_DKK==5
    assert FineManagement.due_date(BORROWED)==BORROWED+timedelta(days=14)
