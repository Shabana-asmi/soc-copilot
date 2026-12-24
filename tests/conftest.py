# ===== tests/conftest.py: GitHub-il data/key illathappol fake pipeline =====

#this is : github has no api key and dataset of our  .so giving fake one . it'll run api tests there 

import sys
import types
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent          # project folder

if not (ROOT / "data" / "raw" / "UNSW_NB15_testing-set.parquet").exists():   # data illenkil maathram
    fake = types.ModuleType("agents.soc_agents")       # oru fake pipeline
    fake.THRESHOLD = 0.3                               # /health-nu vendathu
    fake.X_test = [0, 1, 2]                            # row count-nu
    fake.list_alerts = lambda n=10: []                 # empty list
    fake.public = lambda a: a                          # athu pole thirichu tharum
    fake.analyze = lambda alert_id: {}                 # fake analyze
    fake.decide = lambda *args: {}                     # fake decision
    sys.modules["agents.soc_agents"] = fake            # real file-inu pakaram ithu
    