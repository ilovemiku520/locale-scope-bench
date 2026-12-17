"""New domain mix, optional scoping, mandatory country, rotated menus."""

import random

from .generate import PANELS, SEED, WRITER, profile
from .transfer import cycle

TOPICS = {
    "zh": ("短片、有声书、访谈节目、纪录片", "广播剧、自然纪录片、喜剧短片、烹饪节目"),
    "de": (
        "einen Kurzfilm, ein Hörbuch, eine Interviewsendung und eine Dokumentation",
        "ein Hörspiel, eine Naturdokumentation, eine Kurzfilmkomödie und eine Kochsendung",
    ),
    "ja": (
        "アニメ、ラジオドラマ、講義動画、旅行番組",
        "オーディオブック、科学番組、音楽番組、スポーツドキュメンタリー",
    ),
    "fr": (
        "un film d’animation, une fiction radiophonique, une conférence vidéo et une émission de voyage",
        "un livre audio, une émission scientifique, une émission musicale et un documentaire sportif",
    ),
}


def rotate_suite():
    jobs = []
    for p, (langs, o, v) in enumerate(PANELS):
        for l, lang in enumerate(langs):
            before, after = TOPICS[lang]
            assert before in WRITER[lang]
            for r, (n, c) in enumerate([(2, 2), (0, 1), (1, 0), (2, 2)]):
                a = cycle(o, r)
                b = cycle((v[2], v[0], v[3], v[1]), -r)
                text = WRITER[lang].replace(before, after).format(o=", ".join(a), v=", ".join(b))
                prompt = (profile(lang, n, c) + "\n" + text).strip()
                for arm in "AC":
                    jobs.append(
                        dict(
                            id=f"{p}{l}{r}{arm}",
                            batch="rotate",
                            panel=p,
                            language=l,
                            nationality=n,
                            exposure=c,
                            arm=arm,
                            rotation=r,
                            prompt=prompt,
                        )
                    )
    random.Random(str(SEED) + "rotate").shuffle(jobs)
    return jobs
