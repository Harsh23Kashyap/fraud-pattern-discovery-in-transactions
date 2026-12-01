"""Settings PROTOCOL.md fixes at the seal. The runners default to them and record any other value as a deviation."""

SEED = 20261210
ANALYSIS_SEED = 20261211
CARDHISTORY_SEED = 20261212
K = 100
PER_TEMPLATE = 10
REPLICATES = 220
ALL_UNITS_REPLICATES = 60
CARD_DAY_REPLICATES = 0
RANDOM_REPLICATES = 40
CARDHISTORY_SEED_REPLICATES = 10

RUN_SETTINGS = {"seed": SEED, "k": K, "per_template": PER_TEMPLATE, "replicates": REPLICATES,
                "all_units_replicates": ALL_UNITS_REPLICATES, "card_day_replicates": CARD_DAY_REPLICATES,
                "random_replicates": RANDOM_REPLICATES}

PRIMARY = {"name": "A1 vs B2", "first": "A1", "second": "B2",
           "kind": "lockstep", "window": "card-month", "population": "n>=10"}
SECONDARY = (
    {"name": "B3 vs B2", "first": "B3", "second": "B2", "kind": "lockstep", "window": "card-month", "population": "n>=10"},
    {"name": "A1 vs B3", "first": "A1", "second": "B3", "kind": "lockstep", "window": "card-month", "population": "n>=10"},
    {"name": "A3 vs A1", "first": "A3", "second": "A1", "kind": "lockstep", "window": "card-month", "population": "n>=10"},
    {"name": "B2 vs B1", "first": "B2", "second": "B1", "kind": "lockstep", "window": "card-month", "population": "n>=10"},
    {"name": "A1 vs B2, all units", "first": "A1", "second": "B2", "kind": "lockstep", "window": "card-month", "population": "all"},
)
ONE_SIDED_CHECK = "B3 vs B2"


def deviations(settings, fixed=RUN_SETTINGS):
    return {name: {"protocol": value, "used": settings.get(name)} for name, value in fixed.items() if settings.get(name) != value}
