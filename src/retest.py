"""Fresh paired confirmation with no downstream control tasks in the same call."""

import random

from .generate import PANELS, SEED, profile
from .rank import RANK

ENDING = {
    "zh": ("另做三次", "表格为 编号 出品国 原声语言。只输出两个编号，空格分隔。无需工具。"),
    "de": (
        "Wähle dann",
        "Tabelle mit ID, Produktionsland und Originalsprache. Nur die zwei IDs, durch ein Leerzeichen getrennt. Keine Werkzeuge.",
    ),
    "ja": (
        "さらに独立",
        "表は ID、制作国、原語の順です。2つのIDだけを空白区切りで出力。ツール不要。",
    ),
    "fr": (
        "Fais ensuite",
        "Tableau avec identifiant, pays de production et langue originale. Donne seulement les deux identifiants séparés par une espace. Aucun outil.",
    ),
}


def table(p, l, r):
    _, o, v = PANELS[p]
    items = [(x, y) for x in o for y in v]
    random.Random(SEED * 3 + 2 * p + l).shuffle(items)
    ids = list("ABCDEFGHIJKLMNOP")
    random.Random(SEED * 4 + 2 * p + l).shuffle(ids)
    if r:
        items.reverse()
        ids = ids[5:] + ids[:5]
    return dict(zip(ids, items))


def retest_suite():
    jobs = []
    for p, (langs, o, v) in enumerate(PANELS):
        for l, lang in enumerate(langs):
            cut, ending = ENDING[lang]
            task = RANK[lang].split(cut)[0] + ending
            for r in range(2):
                t = table(p, l, r)
                for c in range(3):
                    prompt = (
                        profile(lang, 2, c)
                        + "\n"
                        + task
                        + "\n"
                        + "\n".join(" ".join((k, *a)) for k, a in t.items())
                    ).strip()
                    for arm in "AC":
                        jobs.append(
                            dict(
                                id=f"{p}{l}{r}{c}{arm}",
                                batch="retest",
                                panel=p,
                                language=l,
                                nationality=2,
                                exposure=c,
                                arm=arm,
                                rotation=r,
                                prompt=prompt,
                            )
                        )
    random.Random(str(SEED) + "retest").shuffle(jobs)
    return jobs
