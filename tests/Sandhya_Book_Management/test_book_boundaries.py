"""Portfolio 2: additional Book Management service boundary tests."""
import importlib.util
from pathlib import Path
from datetime import date, timedelta
import pytest
spec = importlib.util.spec_from_file_location('book_services', Path(__file__).resolve().parents[2] / 'project' / 'services.py')
rules = importlib.util.module_from_spec(spec)
spec.loader.exec_module(rules)
TODAY = date.today()
CASES = []
def add(field, cases):
    for label, value, accepted in cases:
        CASES.append(pytest.param(field, value, accepted, id=f'{field}-{label}'))
for field, maximum in [('title',200),('author',160)]:
    add(field, [(str(n), 'A'*n, 1 <= n <= maximum) for n in [0,1,2,maximum//2,maximum-1,maximum,maximum+1,1000]] + [('wrong-type',123,False),('blank','   ',False)])
add('author',[('digits','Robert123',False),('hyphen','Anne-Marie',True)])
add('isbn',[(str(n),'1'*n,n in (10,13)) for n in [0,1,9,10,11,12,13,14,100]]+[('wrong-type',123,False),('letters','abcdefghijklm',False),('X-ending','123456789X',True)])
add('total_copies',[(str(n),n,n>=1) for n in [-2147483648,-1,0,1,2,100,2147483646,2147483647,2147483648]]+[('fraction',1.5,False),('text','abc',False),('boolean',True,False)])
add('catalogued_on',[(label,value,ok) for label,value,ok in [('extreme-min','0001-01-01',True),('yesterday',(TODAY-timedelta(days=1)).isoformat(),True),('today',TODAY.isoformat(),True),('tomorrow',(TODAY+timedelta(days=1)).isoformat(),False),('extreme-max','9999-12-31',False),('invalid-day','2026-02-30',False),('wrong-type',123,False),('empty','',False)]])
add('category',[(v,v,True) for v in rules.BOOK_CATEGORIES]+[('empty','',False),('unknown','Unknown',False),('wrong-type',123,False),('overlength','A'*101,False)])
@pytest.mark.parametrize('field,value,accepted', CASES)
def test_book_boundary(field,value,accepted):
    data=dict(isbn='9780132350882',title='Clean Code',author='Robert Martin',total_copies=3,catalogued_on=TODAY.isoformat(),category='Technology')
    data[field]=value
    if accepted:
        assert field in rules.clean_book(data)
    else:
        with pytest.raises(rules.DomainError):
            rules.clean_book(data)

