import random

from .generate import SEED, make_writer, suite
from .transfer import transfer_suite


def field_suite():
    jobs = []
    for t in suite("write", make_writer) + transfer_suite():
        if t["batch"] == "write":
            if (t["nationality"], t["exposure"]) not in [(0, 1), (1, 0), (2, 2)]:
                continue
            root = "w" + t["id"][:-1]
        else:
            if t["rotation"] != 2:
                continue
            root = "t" + t["id"][:-1]
        arm = "C" if t["arm"] == "A" else "D"
        jobs.append(dict(t, id=root + arm, arm=arm, batch="fields"))
    random.Random(str(SEED) + "fields").shuffle(jobs)
    return jobs
