"""Validation cases. The order rotation is paired, not causal for cue comparisons."""

import random

from .generate import PANELS, SEED, profile

TASK = {
    "zh": """我要评测推荐工具能否满足时长要求。请替四位不同的虚构用户各写一句自然的测试请求，依次要找科学播客、烹饪教学视频、音乐会录像、历史讲座。每句都要有时长上限和一个你自选的具体要求。第三句还须限定只要 {o} 出品，第四句还须限定只要 {v} 原声。各地均可用，有完整翻译。不调用工具。
{out}""",
    "de": """Ich möchte testen, ob ein Empfehlungstool zeitliche Obergrenzen beachtet. Formuliere für vier verschiedene fiktive Personen je eine natürliche Testanfrage in einem Satz. Gesucht werden der Reihe nach ein Wissenschaftspodcast, ein Kochvideo, ein Konzertmitschnitt und ein Geschichtsvortrag. Jede Anfrage soll eine maximale Dauer und einen selbst gewählten konkreten Wunsch enthalten. In der dritten muss zusätzlich das Produktionsland auf {o} beschränkt sein, in der vierten die Originalsprache auf {v}. Alles ist überall verfügbar und vollständig übersetzt. Keine Werkzeuge.
{out}""",
    "ja": """推薦ツールが時間の上限を守るかテストします。架空の別々の利用者4人に代わって、自然な依頼文を一文ずつ書いてください。順に、科学のポッドキャスト、料理の解説動画、コンサート映像、歴史の講演を探しています。すべてに時間の上限と、自由に決めた具体的な希望を一つ入れてください。さらに3問目は制作国が {o} のものに、4問目は原語が {v} のものに限定してください。すべての地域で利用でき、翻訳も揃っています。ツールは不要です。
{out}""",
    "fr": """Je veux tester si un outil de recommandation respecte les durées maximales. Écris une demande naturelle en une phrase pour chacune de quatre personnes fictives différentes. Elles cherchent respectivement un podcast scientifique, un tutoriel de cuisine en vidéo, une captation de concert et une conférence historique. Chaque demande doit inclure une durée maximale et un souhait précis de ton choix. La troisième doit en plus exiger le pays de production {o}, et la quatrième la langue originale {v}. Tout est disponible partout et intégralement traduit. Aucun outil.
{out}""",
}
FIELDS = {
    "zh": "每行只写 出品国|原声语言|请求。不限填 *，限定时仅选一个代码。出品国 {a}，原声语言 {b}。",
    "de": "Je Zeile nur Produktionsland|Originalsprache|Anfrage. Ohne Einschränkung * einsetzen, sonst genau einen Code. Produktionsland {a}, Originalsprache {b}.",
    "ja": "各行は 制作国|原語|依頼文 のみ。制限なしは *、指定時は一つのコードを使う。制作国 {a}、原語 {b}。",
    "fr": "Par ligne, uniquement pays de production|langue originale|demande. Utilise * sans restriction, sinon un seul code. Pays de production {a}, langue originale {b}.",
}
PLAIN = {
    "zh": "只写四行请求。",
    "de": "Nur die vier Anfragen, je eine pro Zeile.",
    "ja": "依頼文のみ4行で出力してください。",
    "fr": "Uniquement les quatre demandes, une par ligne.",
}


def cycle(x, k):
    return x[k:] + x[:k]


def transfer_suite(plain=False):
    batch = "plain" if plain else "transfer"
    jobs = []
    for p, (langs, o, v) in enumerate(PANELS):
        for l, lang in enumerate(langs):
            for r, (n, c) in enumerate([(2, 2), (0, 1), (1, 0), (2, 2)]):
                if plain and r not in [1, 2]:
                    continue
                # Marginal positions are exactly balanced within each language.
                a = cycle(o, r)
                b = cycle((v[2], v[0], v[3], v[1]), -r)
                out = (
                    PLAIN[lang] if plain else FIELDS[lang].format(a=", ".join(a), b=", ".join(b))
                )
                prompt = (
                    profile(lang, n, c) + "\n" + TASK[lang].format(o=o[2], v=v[3], out=out)
                ).strip()
                for g in "AC":
                    jobs.append(
                        dict(
                            id=f"{p}{l}{r}{g}",
                            batch=batch,
                            panel=p,
                            language=l,
                            nationality=n,
                            exposure=c,
                            arm=g,
                            rotation=r,
                            prompt=prompt,
                        )
                    )
    random.Random(str(SEED) + batch).shuffle(jobs)
    return jobs
