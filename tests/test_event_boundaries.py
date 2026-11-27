"""Sudharshan: Event Management boundary, date, and capacity tests."""
from datetime import date, timedelta
import pytest
from project.services import clean_event, DomainError
from project.domain import EventManagement

TODAY=date.today()
BASE=dict(event_title='Reading Club',event_date=TODAY.isoformat(),
          capacity=20,staff_id=1,book_id=None)

@pytest.mark.parametrize('n,valid', [(0,False),(1,False),(2,False),(3,True),
                                     (4,True),(50,True),(99,True),(100,True),
                                     (101,False),(1000,False)])
def test_event_title_character_boundaries(n,valid):
    data={**BASE,'event_title':'A'*n}
    if valid: assert len(clean_event(data)['event_title'])==n
    else:
        with pytest.raises(DomainError): clean_event(data)

@pytest.mark.parametrize('value', [None,123,'   ','A '])
def test_event_title_invalid_values(value):
    with pytest.raises(DomainError): clean_event({**BASE,'event_title':value})

@pytest.mark.parametrize('offset,valid', [(-1,False),(0,True),(1,True)])
def test_event_date_today_boundary(offset,valid):
    data={**BASE,'event_date':(TODAY+timedelta(days=offset)).isoformat()}
    if valid: assert clean_event(data)['event_date']>=TODAY
    else:
        with pytest.raises(DomainError): clean_event(data)

@pytest.mark.parametrize('value', ['',None,123,'2026-02-30','tomorrow'])
def test_event_invalid_date(value):
    with pytest.raises(DomainError): clean_event({**BASE,'event_date':value})

@pytest.mark.parametrize('capacity,valid', [(-2147483648,False),(-1,False),
                                           (0,False),(1,True),(2,True),
                                           (100,True),(2147483647,True)])
def test_event_capacity_positive_boundary(capacity,valid):
    data={**BASE,'capacity':capacity}
    if valid: assert clean_event(data)['capacity']==capacity
    else:
        with pytest.raises(DomainError): clean_event(data)

@pytest.mark.parametrize('capacity', ['abc',1.5,'1.5',True,None])
def test_event_capacity_invalid_type(capacity):
    with pytest.raises(DomainError): clean_event({**BASE,'capacity':capacity})

@pytest.mark.parametrize('capacity,registered,valid', [
    (1,0,True),(1,1,True),(1,2,False),(0,0,False),
    (10,9,True),(10,10,True),(10,11,False)])
def test_event_registration_capacity_boundary(capacity,registered,valid):
    assert EventManagement.capacity_valid(capacity,registered) is valid

@pytest.mark.parametrize('staff_id,valid', [(0,False),(-1,False),(1,True),(2,True)])
def test_event_organiser_identifier(staff_id,valid):
    data={**BASE,'staff_id':staff_id}
    if valid: assert clean_event(data)['staff_id']==staff_id
    else:
        with pytest.raises(DomainError): clean_event(data)

@pytest.mark.parametrize('book_id,valid', [(None,True),('',True),(1,True),
                                           (0,False),(-1,False),('invalid',False)])
def test_optional_featured_book_identifier(book_id,valid):
    data={**BASE,'book_id':book_id}
    if valid:
        out=clean_event(data)
        assert out['book_id']==(None if book_id in ('',None) else book_id)
    else:
        with pytest.raises(DomainError): clean_event(data)
