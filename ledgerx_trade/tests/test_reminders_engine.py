from datetime import date

from ledgerx_trade.engine.reminders import container_due, docs_due

T = date(2026, 12, 9)


def test_docs_due_when_arrival_is_near_or_passed():
	assert docs_due(date(2026, 12, 12), T, 5)
	assert docs_due(date(2026, 12, 1), T, 5)  # already arrived and still missing documents
	assert not docs_due(date(2026, 12, 20), T, 5)


def test_docs_not_due_without_an_arrival_date():
	assert not docs_due(None, T, 5)


def test_container_due_before_and_after_free_days_end():
	assert container_due(date(2026, 12, 10), None, T, 2) == "ends_soon"
	assert container_due(date(2026, 12, 9), None, T, 2) == "ends_soon"
	assert container_due(date(2026, 12, 5), None, T, 2) == "charging"
	assert container_due(date(2026, 12, 30), None, T, 2) is None


def test_container_already_returned_needs_no_reminder():
	assert container_due(date(2026, 12, 5), date(2026, 12, 8), T, 2) is None
	assert container_due(None, None, T, 2) is None
