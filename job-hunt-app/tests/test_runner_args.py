from app.runner import DEFAULT_SCORING_LIMIT, parse_args


def test_limit_defaults_to_a_bounded_value_when_not_given():
    # The unattended daily run (scripts/run.sh) never passes --limit - a
    # real run tried to score 1673 backlogged jobs in one go before this
    # default existed, which at ~20-45s per job via CLAUDE_PROVIDER=claude_code
    # would have taken many hours.
    args = parse_args([])
    assert args.limit == DEFAULT_SCORING_LIMIT
    assert DEFAULT_SCORING_LIMIT > 0


def test_limit_explicit_value_overrides_default():
    args = parse_args(["--limit", "5"])
    assert args.limit == 5


def test_limit_zero_means_unlimited_by_convention():
    # runner.run() interprets limit=0 as "no limit" (see its
    # `effective_limit = None if not limit else limit` line) - just
    # confirming parse_args itself passes 0 through rather than treating it
    # as falsy/absent.
    args = parse_args(["--limit", "0"])
    assert args.limit == 0
