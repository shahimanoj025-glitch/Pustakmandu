# FILE GUIDE: Application services: validate user input before data reaches MySQL.
BOOK_CATEGORIES = ('Fiction', 'Non-fiction', 'Science', 'Technology', 'History', 'Biography', 'Children', 'Education', 'Literature', 'Reference', 'Uncategorised')

"""Application layer: pure validation and calculation functions (unit-testable)."""
from datetime import date, timedelta
import re

LOAN_DAYS = 14  # Borrowing period used by the application.
FINE_PER_DAY_DKK = 5  # Overdue fine per day in DKK.

class DomainError(ValueError):
    # PURPOSE: Provide   init   functionality.
    def __init__(self, message, status=400):
        """Validation error with an HTTP status for API responses."""
        super().__init__(message)
        self.status = status

# PURPOSE: Reject missing or blank text; enforce maximum field length.
def required(value, name, limit=160):
    """Required."""
    if not isinstance(value, str) or not value.strip():
        raise DomainError(f'{name} is required.')
    value = value.strip()
    if len(value) > limit:
        raise DomainError(f'{name} must be at most {limit} characters.')
    return value

# PURPOSE: Normalise email casing and check basic email format.
def valid_email(value):
    """Valid email."""
    email = required(value, 'Email', 254).lower()
    if not re.fullmatch(r'[^\s@]+@[^\s@]+\.[^\s@]+', email):
        raise DomainError('Enter a valid email address.')
    return email

# PURPOSE: Reject invalid calendar dates before inserting them into MySQL.
def valid_date(value, field):
    """Valid date."""
    try:
        if isinstance(value, date): return value
        return date.fromisoformat(value)
    except (TypeError, ValueError):
        raise DomainError(f'{field} must be a valid YYYY-MM-DD date.')

# PURPOSE: Reject negative, fractional or nonnumeric values.
def positive_int(value, field, allow_zero=False):
    """Positive int."""
    if isinstance(value, bool):
        raise DomainError(f'{field} must be a number.')
    try:
        x = int(value)
    except (ValueError, TypeError):
        raise DomainError(f'{field} must be a number.')
    if isinstance(value, str) and str(x) != value.strip():
        raise DomainError(f'{field} must be a whole number.')
    if isinstance(value, float) and not value.is_integer():
        raise DomainError(f'{field} must be a whole number.')
    if x < (0 if allow_zero else 1):
        raise DomainError(f'{field} must be {"zero or more" if allow_zero else "positive"}.')
    return x

# PURPOSE: Provide optional int functionality.
def optional_int(value, field):
    """Optional int."""
    if value is None or value == '':
        return None
    return positive_int(value, field)

# PURPOSE: Calculate days past the fixed borrowing deadline.
def overdue_days(borrow_date, returned_date=None, today=None):
    """Overdue days."""
    borrowed = valid_date(borrow_date, 'Borrow date')
    end = valid_date(returned_date, 'Return date') if returned_date else (today or date.today())
    return max(0, (end - (borrowed + timedelta(days=LOAN_DAYS))).days)

# PURPOSE: Calculate amount using overdue days multiplied by the daily fine rate.
def fine_amount(borrow_date, returned_date=None, today=None):
    """Fine amount."""
    return overdue_days(borrow_date, returned_date, today) * FINE_PER_DAY_DKK

# PURPOSE: Provide person name functionality.
def person_name(value, field='Full name'):
    """Names can contain letters, spaces, apostrophes, periods and hyphens; not digits."""
    name = required(value, field)
    if not any(char.isalpha() for char in name):
        raise DomainError(f'{field} must contain letters.')
    if any(not (char.isalpha() or char in " -'.") for char in name):
        raise DomainError(f'{field} must contain letters only (spaces, hyphens and apostrophes are allowed).')
    return name


# PURPOSE: Provide not future functionality.
def not_future(value, field):
    day = valid_date(value, field)
    if day > date.today():
        raise DomainError(f'{field} cannot be in the future.')
    return day


# PURPOSE: Provide not past functionality.
def not_past(value, field):
    day = valid_date(value, field)
    if day < date.today():
        raise DomainError(f'{field} cannot be in the past.')
    return day


# PURPOSE: Provide valid isbn functionality.
def valid_isbn(value):
    """ISBN-10 (optionally ending in X) or numeric ISBN-13."""
    isbn = required(value, 'ISBN', 13)
    if not (re.fullmatch(r'\d{13}', isbn) or re.fullmatch(r'\d{9}[\dXx]', isbn)):
        raise DomainError('ISBN must have 13 digits, or 10 characters (ISBN-10 may end in X).')
    return isbn.upper()


# PURPOSE: Validate the seven-field Staff entity and the optional new password.
def clean_staff(data, create=True):
    from .security import STAFF_ROLES
    name = person_name(data.get('full_name'))
    email = valid_email(data.get('email'))
    role = required(data.get('staff_role'), 'Staff role', 80)
    if role not in STAFF_ROLES:
        raise DomainError('Choose a valid staff role.')
    hired = not_future(data.get('hire_date'), 'Hire date')
    password = data.get('password')
    from datetime import date

    if date.fromisoformat(str(hired)) < date(1000, 1, 1):
        raise DomainError('Invalid hire date.')

    if create or (password is not None and password != ''):
        if not isinstance(password, str):
            raise DomainError('Password must be text.')
        if not password.strip() or len(password) < 10:
            raise DomainError('Password must contain at least 10 characters.')
    return {'full_name': name, 'email': email, 'staff_role': role, 'hire_date': hired, 'password': password}


# PURPOSE: Provide clean book functionality.
def clean_book(data):
    return {
        'isbn': valid_isbn(data.get('isbn')),
        'title': required(data.get('title'), 'Title', 200),
        'author': person_name(data.get('author'), 'Author'),
        'total_copies': positive_int(data.get('total_copies'), 'Total copies'),
        'catalogued_on': not_future(data.get('catalogued_on'), 'Date added'),
        'category': book_category(data.get('category')),
    }


# PURPOSE: Provide clean member functionality.
def clean_member(data, create=True):
    joined = valid_date(data.get('join_date'), 'Join date')
    expiry = valid_date(data.get('expiry_date'), 'Expiry date')
    if create and joined < date.today():
        raise DomainError('Join date cannot be in the past for a new member.')
    if expiry < date.today():
        raise DomainError('Expiry date cannot be in the past.')
    if expiry < joined:
        raise DomainError('Expiry date cannot precede join date.')
    return {'full_name': person_name(data.get('full_name')),
            'email': valid_email(data.get('email')), 'join_date': joined, 'expiry_date': expiry}


# PURPOSE: Provide clean event functionality.
def clean_event(data):
    # The event form and the application layer both require meaningful titles.
    title = required(data.get('event_title'), 'Event title', 100)
    if len(title) < 3:
        raise DomainError('Event title must contain at least 3 characters.')
    return {'event_title': title,
            'event_date': not_past(data.get('event_date'), 'Event date'),
            'capacity': positive_int(data.get('capacity'), 'Capacity'),
            'staff_id': positive_int(data.get('staff_id'), 'Organiser staff ID'),
            'book_id': optional_int(data.get('book_id'), 'Featured book ID')}


# PURPOSE: Provide book category functionality.
def book_category(value):
    """Business layer: accept only the shared catalogue taxonomy."""
    chosen = required(value, 'Category', 100)
    if chosen not in BOOK_CATEGORIES:
        raise DomainError('Select a valid book category.')
    return chosen
