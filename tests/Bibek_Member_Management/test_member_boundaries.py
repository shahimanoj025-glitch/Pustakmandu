"""Bibek: Member Management boundary validation. No database needed."""
from datetime import date, timedelta
import pytest
from project.services import clean_member, DomainError
from project.domain import MemberManagement

TODAY=date.today()
BASE=dict(full_name='Bibek Shrestha', email='bibek@example.com',
          join_date=TODAY.isoformat(), expiry_date=(TODAY+timedelta(days=365)).isoformat())

@pytest.mark.parametrize('n,valid', [(0,False),(1,True),(2,True),(80,True),
                                     (159,True),(160,True),(161,False),(1000,False)])
def test_member_full_name_boundaries(n,valid):
    data={**BASE,'full_name':'A'*n}
    if valid: assert len(clean_member(data)['full_name'])==n
    else:
        with pytest.raises(DomainError): clean_member(data)

@pytest.mark.parametrize('value', [None,123,'  ','Bibek123','@/#'])
def test_member_invalid_name(value):
    with pytest.raises(DomainError): clean_member({**BASE,'full_name':value})

@pytest.mark.parametrize('n,valid', [(0,False),(1,True),(2,True),(100,True),
                                     (249,True),(250,False),(500,False)])
def test_member_email_length_boundaries(n,valid):
    value='a'*n+'@x.co'
    data={**BASE,'email':value}
    if valid: assert clean_member(data)['email']==value
    else:
        with pytest.raises(DomainError): clean_member(data)

@pytest.mark.parametrize('value', [None,123,'','a@','a@b','a b@x.co'])
def test_member_invalid_email(value):
    with pytest.raises(DomainError): clean_member({**BASE,'email':value})

@pytest.mark.parametrize('offset,valid', [(-1,False),(0,True),(1,True)])
def test_new_member_join_date_boundary(offset,valid):
    value=(TODAY+timedelta(days=offset)).isoformat()
    # Keep expiry after any allowed join date.
    data={**BASE,'join_date':value}
    if valid: assert clean_member(data)['join_date'].isoformat()==value
    else:
        with pytest.raises(DomainError): clean_member(data)

def test_member_edit_allows_historical_join_date():
    value=(TODAY-timedelta(days=365)).isoformat()
    assert clean_member({**BASE,'join_date':value},create=False)['join_date'].isoformat()==value

@pytest.mark.parametrize('offset,valid', [(-1,False),(0,True),(1,True)])
def test_member_expiry_today_boundary(offset,valid):
    data={**BASE,'expiry_date':(TODAY+timedelta(days=offset)).isoformat()}
    if valid: assert clean_member(data)['expiry_date']>=TODAY
    else:
        with pytest.raises(DomainError): clean_member(data)

@pytest.mark.parametrize('value', ['2026-02-30','today','',123,None])
def test_member_invalid_dates(value):
    for key in ('join_date','expiry_date'):
        with pytest.raises(DomainError): clean_member({**BASE,key:value})

def test_expiry_cannot_precede_join_date():
    data={**BASE,'join_date':(TODAY+timedelta(days=2)).isoformat(),
          'expiry_date':(TODAY+timedelta(days=1)).isoformat()}
    with pytest.raises(DomainError): clean_member(data)

@pytest.mark.parametrize('active,joined,expiry,allowed', [
    (True,-1,1,True),(True,0,0,True),(False,-1,1,False),
    (True,1,2,False),(True,-2,-1,False)])
def test_member_borrow_eligibility_boundaries(active,joined,expiry,allowed):
    assert MemberManagement.may_borrow(active,TODAY+timedelta(days=joined),
             TODAY+timedelta(days=expiry),today=TODAY) is allowed
