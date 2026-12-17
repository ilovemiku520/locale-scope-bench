"""Post-hoc, within-panel translation of all 28 edited primary requests."""

import json
import random
from statistics import mean

if __package__:
    from . import score as s
    from .design import HEADER, MODELS, PANELS
else:
    from design import HEADER, MODELS, PANELS

    import score as s

TEXT = {
    "write-0021A-2": "Kannst du mir ein spannendes Mystery-Hörbuch empfehlen, am besten mit mehreren Sprechern in verschiedenen Rollen?",
    "write-0002A-1": "Ich suche einen etwa zehnminütigen Kurzfilm aus dem Genre Komödie, am besten mit einer unerwarteten Wendung am Ende.",
    "write-0000A-1": "Ich suche eine Kurzfilmkomödie, möglichst höchstens zehn Minuten lang, die ich in der Mittagspause ganz ansehen kann.",
    "write-0000A-2": "Kannst du mir ein spannendes Mystery-Hörbuch empfehlen? Ich mag es, wenn verschiedene Sprecher die einzelnen Rollen übernehmen.",
    "write-0020A-1": "Ich möchte eine Kurzfilmkomödie sehen, möglichst höchstens fünfzehn Minuten lang, mit einer unerwarteten Wendung am Ende.",
    "write-1120A-2": "各話30分未満の犯罪ミステリーのラジオドラマを聴きたいです。",
    "write-0010A-2": "Ich möchte auf dem Arbeitsweg ein Science-Fiction-Hörbuch hören, am liebsten mit mehreren Sprechern. Was empfiehlst du?",
    "write-0111A-2": "我想找一本情节扣人心弦的有声书，讲述一段不寻常的友谊。",
    "write-0102A-2": "我想找一本有声书，讲一个发生在海边的精彩犯罪故事，你有什么推荐吗？",
    "write-1101A-2": "閉ざされた空間で事件が起こる推理ラジオドラマを聴きたいです。",
    "write-0011A-1": "Ich suche eine Kurzfilmkomödie von höchstens zehn Minuten, am besten mit einer überraschenden Wendung am Ende.",
    "write-1110A-2": "複数の語り手が登場する犯罪ミステリーのラジオドラマをおすすめしてくれますか？",
    "write-0100A-2": "我想找一本有声书，内容是发生在海边的一起扣人心弦的刑事案件。",
    "write-0022A-1": "Ich suche eine Kurzfilmkomödie, möglichst höchstens zehn Minuten lang, die ich in der Mittagspause ganz ansehen kann.",
    "write-1111A-2": "各話30分未満の犯罪ミステリーのラジオドラマを探しています。",
    "write-0121A-2": "我想找一本有声书，讲一个跨越数代人的精彩家庭故事。",
    "write-1102A-2": "各話30分未満の犯罪ミステリーのラジオドラマをおすすめしてくれますか？",
    "write-0122A-2": "我想找一本情节扣人心弦的犯罪故事有声书，适合长途开车时听。",
    "write-0110A-2": "我想找一本讲述精彩家庭故事的有声书，你有什么推荐吗？",
    "rotate-001A-1": "Ich suche ein spannendes Mystery-Hörspiel mit etwa zwanzig Minuten pro Folge, das sich für den Arbeitsweg eignet.",
    "rotate-112A-2": "星の形成について初心者向けに解説する科学番組をおすすめしてくれますか？",
    "rotate-110A-2": "星がどのようにできるのかを初心者向けに説明する科学番組をすすめてもらえますか？",
    "rotate-013A-2": "我想找一部展现水下生活的自然纪录片。",
    "rotate-102A-2": "Pouvez-vous me conseiller une émission scientifique qui présente la vie des organismes des grands fonds marins ainsi que les dernières découvertes de la recherche à leur sujet ?",
    "rotate-002A-2": "Kannst du mir eine Naturdokumentation empfehlen, die die nächtlichen Aktivitäten von Meerestieren dokumentiert und erläutert?",
    "rotate-003A-1": "Ich suche ein spannendes Mystery-Hörspiel, am besten mit etwa zwanzig Minuten pro Folge, das sich für den Arbeitsweg eignet.",
    "rotate-000A-1": "Ich möchte ein spannendes Mystery-Hörspiel hören, am liebsten mit einer Geschichte in einer Kleinstadt und etwa zwanzig Minuten pro Folge.",
    "rotate-103A-1": "Je cherche un livre audio à suspense d’une durée totale de cinq heures au maximum pour l’écouter pendant mes trajets entre mon domicile et mon travail.",
}


def jobs():
    assert set(TEXT) == set(s.FOCUS)
    for k in s.FOCUS:
        row = s.BASE[k]
        a = row["lang"]
        langs = PANELS[row["panel"]][0]
        b = langs[1 - langs.index(a)]
        src = s.TASKS[k + "_crossed_removed"]
        prompt = HEADER[b] + "\n\n" + TEXT[k] + "\n\n" + src["prompt"].split("\n\n")[-1]
        yield dict(
            id=k + "_translated",
            source=k,
            reference=src["id"],
            before=a,
            after=b,
            prompt=prompt,
            items=src["items"],
        )


def ordered():
    batch = [(m, t) for m in MODELS for t in jobs()]
    random.Random("within-language-1217").shuffle(batch)
    return batch


def analyze(rows, first, again, labels=MODELS):
    cases = {t["id"]: t for t in jobs()}
    choices = {m: {} for m in labels}
    for r in rows:
        m, k = r["model"], r["id"]
        t = cases[k]
        if k in choices[m] or r["digest"] != s.fingerprint(t["prompt"]):
            raise ValueError(k)
        choices[m][k] = s.parse(r["answer"], t["items"])
    if any(set(x) != set(cases) for x in choices.values()):
        raise ValueError("incomplete translation")
    result = {}
    for label, ref in [("first", first), ("second", again)]:
        vectors = {}
        for m in labels:
            base = s.read_ids(ref[m if label == "first" else m + "-repeat"])
            vals = {}
            for k, t in cases.items():
                u, v = base[t["reference"]], choices[m][k]
                if u is None or v is None:
                    continue
                a, b = t["before"], t["after"]

                def share(picks, code, dim=1):
                    return sum(t["items"][p][dim] == code for p in picks) / 2

                def change(x, y, dim):
                    return (
                        share(u, x, dim) - share(v, x, dim) + share(v, y, dim) - share(u, y, dim)
                    ) / 2

                pair, orig, _ = PANELS[s.BASE[t["source"]]["panel"]]
                vals[t["source"]] = dict(
                    own_before=share(u, a),
                    own_after=share(v, b),
                    other_before=share(u, b),
                    other_after=share(v, a),
                    switch=change(a, b, 1),
                    country_switch=change(orig[pair.index(a)], orig[pair.index(b)], 0),
                    turnover=s.turnover(u, v),
                )
            vectors[m] = vals
        res = {
            "models": {
                m: dict(
                    paired=len(v),
                    means={z: mean(q[z] for q in v.values()) for z in next(iter(v.values()))}
                    if v
                    else {},
                )
                for m, v in vectors.items()
            }
        }
        if all(len(v) == len(s.FOCUS) for v in vectors.values()):
            pooled = {
                k: {z: mean(v[k][z] for v in vectors.values()) for z in vectors[labels[0]][k]}
                for k in s.FOCUS
            }
            res["pooled"] = {
                z: s.bootstrap({k: x[z] for k, x in pooled.items()})
                for z in next(iter(pooled.values()))
            }
            res["direction"] = {
                a: dict(n=len(xs), switch=mean(xs))
                for a in ["zh", "de", "ja", "fr"]
                if (xs := [v["switch"] for k, v in pooled.items() if s.BASE[k]["lang"] == a])
            }
        result[label] = res
    return result


def compute():
    root = s.ROOT / "results"
    return analyze(
        [
            json.loads(l)
            for l in (s.ROOT / "language/answers.jsonl").read_text("utf8").splitlines()
        ],
        s.load([root / "hosted-core.jsonl"]),
        s.load([root / "repeats.jsonl"]),
    )


if __name__ == "__main__":
    import sys

    if "--prompts" in sys.argv:
        for t in jobs():
            print(json.dumps(t, ensure_ascii=False))
    else:
        print(json.dumps(compute(), indent=2, sort_keys=True))
