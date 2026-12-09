import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "..", "tools"))
import spec  # noqa: E402

from ledgerx_trade.seed.defaults import COST_TYPES, DOCUMENT_TYPES, TEMPLATES  # noqa: E402


def test_templates_use_only_known_documents_that_fit_their_direction():
	known = dict(DOCUMENT_TYPES)
	for name, (direction, rows) in TEMPLATES.items():
		assert direction in ("Import", "Export")
		for doc, _required in rows:
			assert doc in known, (name, doc)
			assert known[doc] in ("Both", direction), (name, doc)
		assert len({d for d, _ in rows}) == len(rows)


def test_cost_type_categories_exist_in_the_spec_and_money_steps_have_a_type():
	cats = set(spec.COST_CATEGORIES.split("\n"))
	assert {c for c, _ in COST_TYPES.values()} <= cats
	assert {"Customs Duty", "Demurrage"} <= {c for c, _ in COST_TYPES.values()}  # api needs both categories


def test_nothing_in_the_seed_carries_a_rate_or_a_fee():
	text = repr((DOCUMENT_TYPES, TEMPLATES, COST_TYPES)).lower()
	for word in ("pct", "rate", "fee_amount", "%"):
		assert word not in text
