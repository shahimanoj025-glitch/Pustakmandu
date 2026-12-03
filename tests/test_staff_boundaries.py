"""Manoj: Staff Management boundary validation. Run with: python -m pytest -v"""
from datetime import date, timedelta
import pytest
from project.services import clean_staff, DomainError
from project.security import STAFF_ROLES

TODAY = date.today()
BASE = dict(full_name='Manoj Thakuri', email='manoj@example.com',
            staff_role='Librarian', hire_date=TODAY.isoformat(),
            password='SecurePass10')

@pytest.mark.parametrize('length,valid', [
    (0,False),(1,True),(2,True),(80,True),(159,True),
    (160,True),(161,False),(1000,False)])
def test_staff_name_length_boundaries(length, valid):
    data = {**BASE, 'full_name':'A'*length}
    if valid:
        assert len(clean_staff(data)['full_name']) == length
    else:
        with pytest.raises(DomainError): clean_staff(data)

@pytest.mark.parametrize('name', ['', '   ', 'Manoj123', '1', 12345, None])
def test_staff_invalid_names(name):
    with pytest.raises(DomainError): clean_staff({**BASE, 'full_name':name})

@pytest.mark.parametrize('name', ['Anne-Marie', "O'Neil", 'A. Kumar'])
def test_staff_valid_name_punctuation(name):
    assert clean_staff({**BASE, 'full_name':name})['full_name'] == name

@pytest.mark.parametrize('local_length,valid', [
    # total length: local-part + '@x.co' (5 characters)
    (0,False),(1,True),(2,True),(120,True),
    (248,True),(249,True),(250,False),(300,False)])
def test_staff_email_length_boundaries(local_length, valid):
    email = 'a'*local_length + '@x.co'
    data = {**BASE, 'email':email}
    if valid: assert clean_staff(data)['email'] == email
    else:
        with pytest.raises(DomainError): clean_staff(data)

@pytest.mark.parametrize('email', ['', '  ', 'missing-at.example.com',
    'missingdomain@', 'name@domain', 'name @example.com', 123, None])
def test_staff_invalid_email(email):
    with pytest.raises(DomainError): clean_staff({**BASE, 'email':email})

def test_staff_email_is_normalised():
    assert clean_staff({**BASE,'email':'  HELLO@EXAMPLE.COM  '})['email'] == 'hello@example.com'

@pytest.mark.parametrize('role', STAFF_ROLES)
def test_staff_each_allowed_role(role):
    assert clean_staff({**BASE,'staff_role':role})['staff_role'] == role

@pytest.mark.parametrize('role', ['', 'Unknown Role', 'librarian', 123, 'A'*81])
def test_staff_invalid_role(role):
    with pytest.raises(DomainError): clean_staff({**BASE, 'staff_role':role})

@pytest.mark.parametrize('hired,valid', [
    ('1900-01-01',True), ('not-a-date',False), ('2026-02-30',False),
    (12345,False), ('',False), (None,False)])
def test_staff_hire_date_validation(hired,valid):
    data = {**BASE,'hire_date':hired}
    if valid: assert clean_staff(data)['hire_date'].isoformat() == hired
    else:
        with pytest.raises(DomainError): clean_staff(data)

@pytest.mark.parametrize('days_offset,valid', [(-1,True),(0,True),(1,False)])
def test_staff_hire_date_today_boundary(days_offset,valid):
    data = {**BASE,'hire_date':(TODAY+timedelta(days=days_offset)).isoformat()}
    if valid: assert clean_staff(data)['hire_date'] <= TODAY
    else:
        with pytest.raises(DomainError): clean_staff(data)

@pytest.mark.parametrize('length,valid', [
    (0,False),(1,False),(9,False),(10,True),(11,True),(50,True)])
def test_new_staff_password_minimum(length,valid):
    data = {**BASE,'password':'X'*length}
    if valid: assert clean_staff(data)['password'] == 'X'*length
    else:
        with pytest.raises(DomainError): clean_staff(data)

@pytest.mark.parametrize('password', [None, 1234567890, True])
def test_new_staff_password_invalid_types(password):
    with pytest.raises(DomainError): clean_staff({**BASE,'password':password})

@pytest.mark.parametrize('password', [None,''])
def test_staff_edit_can_leave_password_unchanged(password):
    assert clean_staff({**BASE,'password':password},create=False)['password'] == password

def test_staff_edit_rejects_short_new_password():
    with pytest.raises(DomainError):
        clean_staff({**BASE,'password':'123456789'},create=False)


@pytest.mark.parametrize('password', [1234567890, True, [], {}])
def test_staff_edit_invalid_password_type(password):
    with pytest.raises(DomainError):
        clean_staff({**BASE, 'password': password}, create=False)

@pytest.mark.parametrize('create', [True, False])
def test_staff_whitespace_password_rejected(create):
    with pytest.raises(DomainError):
        clean_staff({**BASE, 'password': ' '*10}, create=create)

@pytest.mark.parametrize('length', [100, 128, 129, 300])
def test_staff_long_password_current_policy(length):
    # No upper limit is defined in the archived validator.
    assert clean_staff({**BASE, 'password': 'X'*length})['password'] == 'X'*length

@pytest.mark.parametrize('hired', ['0001-01-01', '0999-12-31'])
def test_staff_date_below_mysql_supported_range(hired):
    with pytest.raises(DomainError):
        clean_staff({**BASE, 'hire_date': hired})

@pytest.mark.parametrize('hired', ['1000-01-01', '1000-01-02', '2024-02-29'])
def test_staff_valid_past_date(hired):
    assert clean_staff({**BASE, 'hire_date': hired})['hire_date'].isoformat() == hired

def test_staff_extreme_future_date():
    with pytest.raises(DomainError):
        clean_staff({**BASE, 'hire_date': '9999-12-31'})
