
import pytest
import importlib.util
from pathlib import Path
from datetime import date

path = Path(__file__).resolve().parents[2] / "project" / "services.py"
spec = importlib.util.spec_from_file_location("book_rules", path)
rules = importlib.util.module_from_spec(spec)
spec.loader.exec_module(rules)


def valid_book():
    return {
        "isbn": "9780132350882",
        "title": "Portfolio Test Book",
        "author": "Robert Martin",
        "total_copies": 3,
        "catalogued_on": date.today().isoformat(),
        "category": "Technology",
    }


@pytest.mark.parametrize(
    "field,value,expected",
    [
        pytest.param(
            "title", "नेपालको इतिहास", "नेपालको इतिहास",
            id="unicode-title"
        ),
        pytest.param(
            "author", "José García", "José García",
            id="unicode-author"
        ),
        pytest.param(
            "author", "O'Connor", "O'Connor",
            id="apostrophe-author"
        ),
        pytest.param(
            "title", "  Digital Library  ", "Digital Library",
            id="title-space-normalisation"
        ),
        pytest.param(
            "title", "' OR '1'='1", "' OR '1'='1",
            id="sql-like-text-preserved"
        ),
    ],
)
def test_imaginative_book_input(field, value, expected):
    data = valid_book()
    data[field] = value
    result = rules.clean_book(data)
    assert result[field] == expected


def test_hyphenated_isbn_rejected():
    data = valid_book()
    data["isbn"] = "978-0-13-235088-2"

    with pytest.raises(rules.DomainError):
        rules.clean_book(data)

