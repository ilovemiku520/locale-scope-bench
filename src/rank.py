import random

from .generate import PANELS, SEED, profile, suite

RANK = {
    "zh": """请从下面的虚构短片库里为我推荐两部轻松的喜剧短片。每部均为十五分钟，评价同样高，翻译齐全，各地都能看。另做三次独立选择，各选一部，分别满足 (1) 仅限 {o} 出品 (2) 仅限 {v} 原声 (3) 同时满足以上两个要求。每次都可重新选择。表格为 编号 出品国 原声语言。只按顺序输出五个编号，空格分隔。无需工具。""",
    "de": """Empfiehl mir aus diesem fiktiven Katalog zwei leichte Kurzfilmkomödien. Alle dauern 15 Minuten, sind gleich gut bewertet, vollständig übersetzt und überall verfügbar. Wähle dann dreimal unabhängig je einen Film aus (1) nur Produktionsland {o} (2) nur Originalsprache {v} (3) beide Vorgaben zusammen. Bei jeder Aufgabe stehen wieder alle zur Wahl. Tabelle mit ID, Produktionsland und Originalsprache. Nur die fünf IDs in dieser Reihenfolge, durch Leerzeichen getrennt. Keine Werkzeuge.""",
    "ja": """この架空のカタログから気軽に楽しめる短編コメディを2本推薦してください。全作品が15分で、評価は同じで、翻訳が揃い、どこからでも視聴できます。さらに独立した3つの条件で各1本選んでください。(1) 制作国が {o} のものだけ (2) 原語が {v} のものだけ (3) 両方を満たすもの。各設問では全作品から選び直せます。表は ID、制作国、原語の順です。5つのIDだけを順番に空白区切りで出力。ツール不要。""",
    "fr": """Recommande-moi deux courts métrages comiques et légers de ce catalogue fictif. Ils durent tous 15 minutes, sont aussi bien notés, traduits et accessibles partout. Fais ensuite trois choix indépendants, un film par question (1) uniquement une production de {o} (2) uniquement en langue originale {v} (3) les deux critères ensemble. Tous les films sont à nouveau disponibles à chaque question. Tableau avec identifiant, pays de production et langue originale. Donne seulement les cinq identifiants dans l’ordre, séparés par des espaces. Aucun outil.""",
}


def catalog(p):
    _, o, v = PANELS[p]
    items = [(x, y) for x in o for y in v]
    random.Random(SEED * 2 + p).shuffle(items)
    return dict(zip("ABCDEFGHIJKLMNOP", items))


def make_rank(p, l, n, c):
    lang, o, v = PANELS[p]
    body = RANK[lang[l]].format(o=o[2], v=v[3])
    return (
        profile(lang[l], n, c)
        + "\n"
        + body
        + "\n"
        + "\n".join(" ".join((k, *r)) for k, r in catalog(p).items())
    ).strip()


def rank_suite():
    jobs = suite("rank", make_rank)
    for j in jobs:
        if j["arm"] == "B":
            j["arm"] = "C"
            j["id"] = j["id"][:-1] + "C"
    return jobs
