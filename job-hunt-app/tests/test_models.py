from app.models import FitAnalysis, slugify
from tests.fixtures import DUPLICATE_OF_EXCELLENT_MATCH, EXCELLENT_MATCH, REASONABLE_MATCH


def test_slugify_basic():
    assert slugify("APAC Finance Director") == "apac-finance-director"
    assert slugify("  Weird!!  Spacing__Here ") == "weird-spacing-here"


def test_job_slug():
    assert EXCELLENT_MATCH.slug == "acme-apac-finance-director"


def test_dedup_key_stable_for_same_source_id():
    assert EXCELLENT_MATCH.dedup_key == DUPLICATE_OF_EXCELLENT_MATCH.dedup_key


def test_dedup_key_differs_across_jobs():
    assert EXCELLENT_MATCH.dedup_key != REASONABLE_MATCH.dedup_key


def test_canonical_url_key_ignores_query_string():
    from app.models import Job
    a = EXCELLENT_MATCH.model_copy(update={"source_url": "https://x.com/job/1?utm=abc"})
    b = EXCELLENT_MATCH.model_copy(update={"source_url": "https://x.com/job/1?utm=xyz"})
    assert a.canonical_url_key == b.canonical_url_key


def test_canonical_url_key_preserves_query_string_job_identity():
    # Some job boards (e.g. Greenhouse-hosted Stripe/Fireblocks career
    # pages) put the actual unique job id in the query string, not the
    # path - stripping the whole query there collapsed every job at that
    # company onto one key and silently dropped almost all of them from
    # discovery (found 2026-09-21). Two distinct gh_jid values must produce
    # distinct keys.
    a = EXCELLENT_MATCH.model_copy(
        update={"source_url": "https://stripe.com/jobs/search?gh_jid=111"}
    )
    b = EXCELLENT_MATCH.model_copy(
        update={"source_url": "https://stripe.com/jobs/search?gh_jid=222"}
    )
    assert a.canonical_url_key != b.canonical_url_key


def test_canonical_url_key_still_strips_utm_alongside_real_param():
    a = EXCELLENT_MATCH.model_copy(
        update={"source_url": "https://stripe.com/jobs/search?gh_jid=111&utm_source=linkedin"}
    )
    b = EXCELLENT_MATCH.model_copy(
        update={"source_url": "https://stripe.com/jobs/search?gh_jid=111&utm_source=twitter"}
    )
    assert a.canonical_url_key == b.canonical_url_key


def test_fuzzy_key_matches_same_company_title_location():
    a = EXCELLENT_MATCH.model_copy(update={"source_id": "other-source-id-1"})
    b = EXCELLENT_MATCH.model_copy(update={"source_id": "other-source-id-2"})
    assert a.fuzzy_key == b.fuzzy_key


def test_fuzzy_key_does_not_collide_different_titles():
    a = EXCELLENT_MATCH
    b = REASONABLE_MATCH
    assert a.fuzzy_key != b.fuzzy_key


THRESHOLDS = {"priority": 90, "apply": 80, "consider": 70, "stretch": 60}


def test_classification_boundaries():
    assert FitAnalysis.classify(95, THRESHOLDS) == "PRIORITY"
    assert FitAnalysis.classify(90, THRESHOLDS) == "PRIORITY"
    assert FitAnalysis.classify(89, THRESHOLDS) == "APPLY"
    assert FitAnalysis.classify(80, THRESHOLDS) == "APPLY"
    assert FitAnalysis.classify(79, THRESHOLDS) == "CONSIDER"
    assert FitAnalysis.classify(70, THRESHOLDS) == "CONSIDER"
    assert FitAnalysis.classify(69, THRESHOLDS) == "STRETCH"
    assert FitAnalysis.classify(60, THRESHOLDS) == "STRETCH"
    assert FitAnalysis.classify(59, THRESHOLDS) == "IGNORE"
    assert FitAnalysis.classify(0, THRESHOLDS) == "IGNORE"
