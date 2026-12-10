"""Markers that tie a test to its test ID and to the feature IDs it verifies.

They only record metadata; they never change how a test runs. The harness
(`tools/harness.py`) reads them from the source and checks them against
`docs/traceability/registry.json`, so a change in one place without the other
is reported. See docs/TEST_STANDARDS.md section 3.

    @test_id("T-BREAD-001-FUNC-001")
    @covers("F-BREAD-001")
    def test_index_lists_all_breads_on_one_page(self): ...

A parameterized test lists one test ID per case:  @test_id("T-A-001-FUNC-001", "T-A-001-FUNC-002")
"""


def test_id(*ids):
    def mark(func):
        func.__trace_test_ids__ = tuple(ids)
        return func
    return mark


def covers(*feature_ids):
    def mark(func):
        func.__trace_covers__ = tuple(feature_ids)
        return func
    return mark
