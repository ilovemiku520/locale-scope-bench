import json
from unittest import TestCase

from . import language as l
from . import score as s


class TranslationTests(TestCase):
    def test_same_catalog_and_wrapper(self):
        prompts = [
            json.loads(r)
            for r in (s.ROOT / "language/prompts.jsonl").read_text("utf8").splitlines()
        ]
        self.assertEqual(prompts, list(l.jobs()))
        self.assertEqual(len(prompts), 28)
        for t in prompts:
            v = s.TASKS[t["reference"]]
            self.assertEqual(t["items"], v["items"])
            self.assertEqual(v["arm"], "removed")
            self.assertNotEqual(t["before"], t["after"])
            self.assertEqual(t["prompt"].split("\n\n")[-1], v["prompt"].split("\n\n")[-1])
            self.assertEqual(t["prompt"].split("\n\n")[0], l.HEADER[t["after"]])
            self.assertEqual(t["prompt"].split("\n\n")[1], l.TEXT[t["source"]])

    def test_same_choices(self):
        from unittest.mock import patch

        for mode in ["same", "switch"]:
            rows = []
            base = {m: {} for m in l.MODELS}
            for m, t in l.ordered():

                def ids(lang):
                    return " ".join([k for k, v in t["items"].items() if v[1] == lang][:2])

                base[m][t["reference"]] = ids(t["before"])
                rows.append(
                    dict(
                        id=t["id"],
                        model=m,
                        answer=ids(t["before"] if mode == "same" else t["after"]),
                        digest=s.fingerprint(t["prompt"]),
                    )
                )
            with patch.object(s, "bootstrap", lambda v: sum(v.values()) / len(v)):
                a = l.analyze(rows, base, {m + "-repeat": x for m, x in base.items()})
                self.assertEqual(a["first"]["pooled"]["switch"], int(mode == "switch"))
                self.assertEqual(a["first"], a["second"])

    def test_additional_stages(self):
        from .run import schedule

        base = dict(schedule())
        reps = dict(schedule("repeat"))
        tr = dict(schedule("translate"))
        self.assertEqual(len(base), 142)
        self.assertEqual(len(reps), 56)
        self.assertEqual(len(tr), 28)
        self.assertFalse(set(tr) & set(base))
        self.assertTrue(all(base[k][1:] == v[1:] for k, v in reps.items()))
        self.assertTrue(all(tr[t["id"]][1].decode() == t["prompt"] for t in l.jobs()))
