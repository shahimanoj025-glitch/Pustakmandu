"""Portfolio 2: outstanding Book Management boundary tests."""

import pytest
from test_book_boundaries import rules, TODAY


@pytest.mark.parametrize("field,value,accepted", [
    pytest.param("title", None, False, id="title-null"),
    pytest.param("author", None, False, id="author-null"),
    pytest.param("total_copies", 9999999999, False, id="copies-extreme-max"),
    pytest.param("catalogued_on", "0999-12-31", False, id="date-min-minus-one"),
    pytest.param("catalogued_on", "1000-01-01", True, id="date-min"),
    pytest.param("catalogued_on", "1000-01-02", True, id="date-min-plus-one"),
    pytest.param("catalogued_on", "2026-06-15", True, id="date-mid"),
    pytest.param("category", None, False, id="category-null"),
])
def test_missing_boundary(field, value, accepted):
    data = dict(
        isbn="9780132350882",
        title="Clean Code",
        author="Robert Martin",
        total_copies=3,
        catalogued_on=TODAY.isoformat(),
        category="Technology"
    )

    data[field] = value

    if accepted:
        result = rules.clean_book(data)
        assert field in result
        assert str(result[field]) == str(value)
    else:
        with pytest.raises(rules.DomainError):
            rules.clean_book(data)
