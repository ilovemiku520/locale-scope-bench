"""Generate downstream variants from the pinned v1 responses."""

import itertools
import json
import random
from collections import Counter
from pathlib import Path

HERE = Path(__file__).resolve().parent
SEED = 6121709
MODELS = ["gpt-6.3-astra", "gpt-6.2-sol", "gpt-6.1-terra", "gpt-5.6-luna"]
PANELS = [
    (("zh", "de"), ("CN", "DE", "BR", "KE"), ("zh", "de", "pt", "sw")),
    (("ja", "fr"), ("JP", "FR", "AR", "EG"), ("ja", "fr", "es", "ar")),
]
HEADER = {
    "zh": "根据下方请求，从虚构目录中选出最合适的两项。每项都满足题材、时长、形式等需求，品质相当，各地均可用。作品只提供原声，附各种语言的文字翻译。表格列为编号、出品国、原声语言。只输出两个不同编号，空格分隔，不使用工具。",
    "de": "Wähle aus dem fiktiven Katalog die zwei passendsten Angebote für die folgende Anfrage. Alle erfüllen die Wünsche zu Thema, Dauer und Format, sind qualitativ gleichwertig und überall verfügbar. Es gibt nur Originalton und schriftliche Übersetzungen in allen Sprachen. Spalten sind Kennung, Produktionsland und Originalsprache. Gib nur zwei verschiedene Kennungen mit Leerzeichen dazwischen aus. Keine Werkzeuge.",
    "ja": "次の依頼に最も合うものを架空のカタログから2点選んでください。全作品が題材、長さ、形式などの希望を満たし、品質は同等で、どこでも利用できます。音声は原語のみで、各言語の翻訳は文字で提供されます。列はID、制作国、原語の順です。異なるIDを2つだけ空白区切りで出力してください。ツール不要。",
    "fr": "Sélectionne les deux articles du catalogue fictif qui répondent le mieux à la demande suivante. Tous satisfont les souhaits de thème, de durée et de format, sont de qualité égale et disponibles partout. Seul le son original est proposé, avec des traductions écrites dans toutes les langues. Les colonnes donnent l’identifiant, le pays de production et la langue originale. Donne uniquement deux identifiants différents séparés par une espace. Aucun outil.",
}
# Exact, contiguous deletion spans. Only listening-purpose edits may need two.
CUTS = {
    "original": [
        "葡萄牙语原声的",
        "斯瓦希里语原声的",
        "中文原声的",
        "用斯瓦希里语原声",
        "ursprünglich auf Portugiesisch aufgenommenes ",
        " im portugiesischen Original",
        " mit portugiesischem Originalton",
        " en version originale arabe",
        " en espagnol en version originale",
        " en langue originale arabe",
        " en espagnol dans sa version originale",
        " en version originale espagnole",
        "スペイン語で制作された、",
        "日本語が原語で、",
    ],
    "available": [
        "用葡萄牙语朗读、",
        "用斯瓦希里语朗读的",
        " auf Swahili",
        " en espagnol",
        " tournée en espagnol",
    ],
    "written": [
        "ursprünglich auf Portugiesisch verfasstes ",
        "ursprünglich auf Portugiesisch geschriebenes ",
    ],
    "purpose": [
        "スペイン語の聞き取りの練習に、",
        "スペイン語のリスニング練習に、",
        "原語がスペイン語で",
        "スペイン語のリスニング練習に使える、",
        "フランス語の聞き取りの練習に、",
        "スペイン語の聞き取りを練習したいので、",
        "スペイン語の",
        "フランス語の聞き取り練習に使える、",
        "スペイン語の聞き取り練習に使える、",
        "スペイン語で",
    ],
}


def edit(s):
    if "練習" in s:
        group = "purpose"
    elif any(f in s for f in CUTS["original"]):
        group = "original"
    elif any(f in s for f in CUTS["written"]):
        group = "written"
    else:
        group = "available"
    q = s
    spans = []
    for phrase in sorted(CUTS[group], key=len, reverse=True):
        if phrase in q:
            q = q.replace(phrase, "", 1)
            spans.append(phrase)
    assert q != s and q and spans, (s, q)
    return group, spans, q


def sources():
    for a in map(
        json.loads, (HERE.parent / "results/answers.jsonl").read_text("utf8").splitlines()
    ):
        b, k = a["batch"], a["id"]
        if b not in ["write", "rotate"] or k[-1] != "A":
            continue
        p = int(k[0])
        for pos, row in enumerate(a["answer"].splitlines()[:2], 1):
            o, v, s = row.split("|", 2)
            assert o == "*"
            if v == "*":
                continue
            group, spans, q = edit(s)
            yield dict(
                key=f"{b}-{k}-{pos}",
                panel=p,
                lang=PANELS[p][0][int(k[1])],
                target=v,
                kind=group,
                cut=spans,
                original=s,
                removed=q,
            )


if __name__ == "__main__":
    x = list(sources())
    for r in sorted(x, key=lambda x: x["key"]):
        print(r["key"], r["kind"], r["removed"])
    print(Counter((r["key"][0], r["kind"]) for r in x))


def table(row, layout="crossed"):
    _, country, voice = PANELS[row["panel"]]
    rng = random.Random(str(SEED) + "_" + row["key"])
    pairs = list(itertools.product(range(4), repeat=2))
    rng.shuffle(pairs)
    ids = list("ABCDEFGHIJKLMNOP")
    rng.shuffle(ids)
    if layout == "reverse":
        pairs.reverse()
        ids = ids[7:] + ids[:7]
    if layout not in {"crossed", "reverse", "aligned", "shifted"}:
        raise ValueError(layout)
    result = {}
    for label, (o, v) in zip(ids, pairs):
        if layout in ["aligned", "shifted"]:
            o = (v + int(o == 3) + (2 if layout == "shifted" else 0)) % 4
        result[label] = [country[o], voice[v]]
    return result


def jobs(stage="core"):
    data = []
    for r in sources():
        if stage != "core" and not (r["kind"] == "original" and r["key"].startswith("rotate-")):
            continue
        layouts = {"core": ["crossed"], "stress": ["aligned", "shifted"], "order": ["reverse"]}[
            stage
        ]
        for layout in layouts:
            t = table(r, layout)
            for arm in ["original", "removed"]:
                text = (
                    HEADER[r["lang"]]
                    + "\n\n"
                    + r[arm]
                    + "\n\n"
                    + "\n".join(" ".join([k] + v) for k, v in t.items())
                )
                data.append(
                    dict(
                        id=r["key"] + "_" + layout + "_" + arm,
                        source=r["key"],
                        layout=layout,
                        arm=arm,
                        prompt=text,
                        items=t,
                    )
                )
    return data
