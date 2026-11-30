import pytest

from app.database import Database
from app.models import FitAnalysis
from tests.fixtures import (
    CONFLICTING_INFORMATION,
    DUPLICATE_OF_EXCELLENT_MATCH,
    EXCELLENT_MATCH,
    MISSING_SALARY,
    POOR_MATCH,
    REASONABLE_MATCH,
)


@pytest.fixture()
def db(tmp_path):
    return Database(tmp_path / "test.db")


def test_new_job_not_marked_existing(db):
    assert db.job_exists(EXCELLENT_MATCH) is False


def test_inserted_job_is_deduplicated_by_source_id(db):
    db.insert_job(EXCELLENT_MATCH)
    assert db.job_exists(DUPLICATE_OF_EXCELLENT_MATCH) is True


def test_different_jobs_are_not_deduplicated(db):
    db.insert_job(EXCELLENT_MATCH)
    assert db.job_exists(REASONABLE_MATCH) is False


def test_missing_salary_job_persists_fine(db):
    db.insert_job(MISSING_SALARY)
    assert db.job_exists(MISSING_SALARY) is True


def test_conflicting_information_job_still_stored_not_silently_dropped(db):
    # A job with internally inconsistent data (title says one location,
    # location field says another) should still be stored - the pipeline's
    # job is to flag the inconsistency downstream (fit analysis), not to
    # silently discard the posting at the dedup/storage layer.
    db.insert_job(CONFLICTING_INFORMATION)
    assert db.job_exists(CONFLICTING_INFORMATION) is True


def test_count_jobs_for_run(db):
    db.insert_job(EXCELLENT_MATCH)
    db.insert_job(REASONABLE_MATCH)
    counts = db.count_jobs_for_run(EXCELLENT_MATCH.discovered_date.isoformat())
    assert counts["new_today"] == 2


def test_dedupe_and_insert_single_transaction(db):
    # This is the batch path runner.py actually uses for discovery - see
    # its docstring for why (a real perf bug: one connection+commit per job
    # was fast locally but very slow on the NAS target's filesystem).
    new_jobs, duplicates = db.dedupe_and_insert(
        [EXCELLENT_MATCH, REASONABLE_MATCH, DUPLICATE_OF_EXCELLENT_MATCH]
    )
    assert {j.dedup_key for j in new_jobs} == {EXCELLENT_MATCH.dedup_key, REASONABLE_MATCH.dedup_key}
    assert duplicates == 1
    assert db.job_exists(EXCELLENT_MATCH) is True
    assert db.job_exists(REASONABLE_MATCH) is True


def test_dedupe_and_insert_against_pre_existing_rows(db):
    db.insert_job(EXCELLENT_MATCH)
    new_jobs, duplicates = db.dedupe_and_insert([DUPLICATE_OF_EXCELLENT_MATCH, REASONABLE_MATCH])
    assert duplicates == 1
    assert [j.dedup_key for j in new_jobs] == [REASONABLE_MATCH.dedup_key]


def test_dedupe_and_insert_empty_list(db):
    new_jobs, duplicates = db.dedupe_and_insert([])
    assert new_jobs == []
    assert duplicates == 0


def _fake_analysis(job) -> FitAnalysis:
    return FitAnalysis(
        job_dedup_key=job.dedup_key, score=50, confidence="LOW",
        classification="STRETCH",
    )


def test_get_unscored_jobs_excludes_scored_ones(db):
    db.insert_job(EXCELLENT_MATCH)
    db.insert_job(REASONABLE_MATCH)
    db.save_fit_analysis(_fake_analysis(EXCELLENT_MATCH))

    unscored = db.get_unscored_jobs()
    assert [j.dedup_key for j in unscored] == [REASONABLE_MATCH.dedup_key]


def test_get_unscored_jobs_respects_limit_and_leaves_rest_for_next_time(db):
    # This is the exact scenario that mattered in production: a --limit
    # smaller than the backlog must not lose track of the rest - see
    # Database.get_unscored_jobs docstring for the real incident.
    for job in (EXCELLENT_MATCH, REASONABLE_MATCH, POOR_MATCH):
        db.insert_job(job)

    first_batch = db.get_unscored_jobs(limit=2)
    assert len(first_batch) == 2
    for job in first_batch:
        db.save_fit_analysis(_fake_analysis(job))

    # The one job left out of the first batch is still there, unscored,
    # ready to be picked up by a later run - not silently dropped.
    remaining = db.get_unscored_jobs()
    assert len(remaining) == 1
    assert db.count_unscored_jobs() == 1


def test_get_unscored_jobs_limit_zero_via_none_is_unlimited(db):
    for job in (EXCELLENT_MATCH, REASONABLE_MATCH, POOR_MATCH):
        db.insert_job(job)
    assert len(db.get_unscored_jobs(limit=None)) == 3


def test_count_unscored_jobs_zero_when_nothing_discovered(db):
    assert db.count_unscored_jobs() == 0


def test_get_unscored_jobs_title_keyword_filter_excludes_irrelevant_titles(db):
    # POOR_MATCH ("Senior Software Engineer, Backend") should never enter
    # the scored backlog when a title_keywords filter is applied, even
    # though it's stored in the DB (discovery/dedup never drops it).
    db.insert_job(EXCELLENT_MATCH)  # "APAC Finance Director"
    db.insert_job(POOR_MATCH)  # "Senior Software Engineer, Backend"

    filtered = db.get_unscored_jobs(title_keywords=["Finance Director", "FP&A"])
    assert [j.dedup_key for j in filtered] == [EXCELLENT_MATCH.dedup_key]
    assert db.count_unscored_jobs(title_keywords=["Finance Director", "FP&A"]) == 1


def test_get_unscored_jobs_title_keyword_filter_is_case_insensitive(db):
    db.insert_job(EXCELLENT_MATCH)  # "APAC Finance Director"
    filtered = db.get_unscored_jobs(title_keywords=["finance director"])
    assert [j.dedup_key for j in filtered] == [EXCELLENT_MATCH.dedup_key]


def test_get_unscored_jobs_no_title_keywords_scores_everything(db):
    # None/empty must preserve the original unfiltered behavior.
    db.insert_job(EXCELLENT_MATCH)
    db.insert_job(POOR_MATCH)
    assert len(db.get_unscored_jobs(title_keywords=None)) == 2
    assert len(db.get_unscored_jobs(title_keywords=[])) == 2


def test_get_unscored_jobs_exclude_keywords_veto_a_target_titles_match(db):
    # A real false positive found 2026-09-22: this title matches "FP&A"
    # (target_titles) but is an engineering role, not a finance one -
    # exclude_titles=["Engineer"] must veto it even though it matched.
    engineering_fpa_role = EXCELLENT_MATCH.model_copy(update={
        "source_id": "acme:9001",
        "title": "Senior Engineer - Business Systems (FP&A)",
    })
    db.insert_job(EXCELLENT_MATCH)  # "APAC Finance Director" - no "Engineer"
    db.insert_job(engineering_fpa_role)

    filtered = db.get_unscored_jobs(title_keywords=["FP&A", "Finance Director"], exclude_keywords=["Engineer"])
    assert [j.dedup_key for j in filtered] == [EXCELLENT_MATCH.dedup_key]
    assert db.count_unscored_jobs(
        title_keywords=["FP&A", "Finance Director"], exclude_keywords=["Engineer"]
    ) == 1


def test_get_unscored_jobs_no_exclude_keywords_keeps_original_behavior(db):
    engineering_fpa_role = EXCELLENT_MATCH.model_copy(update={
        "source_id": "acme:9002",
        "title": "Senior Engineer - Business Systems (FP&A)",
    })
    db.insert_job(engineering_fpa_role)
    assert len(db.get_unscored_jobs(title_keywords=["FP&A"], exclude_keywords=None)) == 1
    assert len(db.get_unscored_jobs(title_keywords=["FP&A"], exclude_keywords=[])) == 1
