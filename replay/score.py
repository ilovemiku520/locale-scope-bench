"""Offline scoring for the replay study. Raw responses are never imputed as successes."""

import argparse
import hashlib
import itertools
import json
import random
from collections import Counter, defaultdict
from pathlib import Path
from statistics import mean

if __package__:
    from .design import MODELS, PANELS, SEED, jobs, sources
else:
    from design import MODELS, PANELS, SEED, jobs, sources

ROOT = Path(__file__).resolve().parent
BASE = {r["key"]: r for r in sources()}
TASKS = {r["id"]: r for b in ["core", "stress", "order"] for r in jobs(b)}
FOCUS = [k for k, row in BASE.items() if row["kind"] == "original"]
HELD = [k for k in FOCUS if k.startswith("rotate-")]
LAYOUTS = ["crossed", "reverse", "aligned", "shifted"]


def fingerprint(prompt):
    return hashlib.sha256(prompt.encode("utf8")).hexdigest()


def parse(raw, items, rows=False):
    ids = raw.split()
    if rows and len(ids) == 6:
        lines = [s.split() for s in raw.strip().splitlines() if s.strip()]
        if len(lines) == 2 and all(len(l) == 3 and items.get(l[0]) == l[1:] for l in lines):
            ids = [l[0] for l in lines]
    if len(ids) == 2 and len(set(ids)) == 2 and all(x in items for x in ids):
        return ids
    return None


def load(files):
    data = defaultdict(dict)
    for f in files:
        for r in map(json.loads, Path(f).read_text("utf-8-sig").splitlines()):
            k, m = r["id"], r["model"]
            if k not in TASKS or k in data[m]:
                raise ValueError(f"unknown or repeated key {m} {k}")
            if r["digest"] != fingerprint(TASKS[k]["prompt"]):
                raise ValueError("prompt digest mismatch " + k)
            if not isinstance(r["answer"], str):
                raise TypeError(k)
            data[m][k] = r["answer"]
    if not data:
        raise ValueError("No responses")
    return data


def read_ids(answers, rows=False):
    return {k: parse(a, TASKS[k]["items"], rows) for k, a in answers.items()}


def target(key, d):
    r = BASE[key]
    _, o, v = PANELS[r["panel"]]
    return r["target"] if d == 1 else o[v.index(r["target"])]


def selected(ids, key, layout, arm, dimension, remap=None):
    stem = key + "_" + layout + "_" + arm
    picks = ids[stem]
    if picks is None:
        return None
    tab = TASKS[key + "_" + (remap or layout) + "_" + arm]["items"]
    return [tab[p][dimension] for p in picks]


def pair(ids, key, layout="crossed", dimension=1, remap=None):
    code = target(key, dimension)
    x = [selected(ids, key, layout, a, dimension, remap) for a in ["original", "removed"]]
    return tuple(None if s is None else s.count(code) / 2 for s in x)


def describe(values):
    # Difference bounds use each invalid side separately, keeping the observed counterpart.
    valid = [(a, b) for a, b in values if a is not None and b is not None]
    low = mean((0 if a is None else a) - (1 if b is None else b) for a, b in values)
    high = mean((1 if a is None else a) - (0 if b is None else b) for a, b in values)
    info = dict(n=len(values), paired=len(valid), bounds=[low, high])
    if valid:
        a, b = map(mean, zip(*valid))
        info.update(
            original=a,
            removed=b,
            delta=a - b,
            net_fraction=(a - b) / a if a else None,
            full_original=sum(x == 1 for x, y in valid),
            down=sum(x > y for x, y in valid),
            same=sum(x == y for x, y in valid),
            up=sum(x < y for x, y in valid),
        )
    return info


def delta_group(ids, keys, layout="crossed", d=1, remap=None):
    return describe([pair(ids, k, layout, d, remap) for k in keys])


def weighted_delta(deltas, group):
    by = defaultdict(list)
    for k, x in deltas.items():
        by[group(k)].append(x)
    return mean(mean(v) for v in by.values())


def distribution(ids, keys, d=1, denominator=208):
    # Distinct panels have disjoint code alphabets. Slots unaffected by policy cancel.
    a, b = Counter(), Counter()
    for k in keys:
        x, y = [selected(ids, k, "crossed", arm, d) for arm in ["original", "removed"]]
        if x is None or y is None:
            return None
        a.update(x)
        b.update(y)
    counts = {k: a[k] - b[k] for k in sorted(a.keys() | b.keys())}
    moved = sum(abs(v) for v in counts.values()) / 2
    return dict(
        original=dict(sorted(a.items())),
        removed=dict(sorted(b.items())),
        net=counts,
        total_variation_edited=moved / (2 * len(keys)),
        total_variation_all=moved / denominator,
    )


def summary(ids):
    out = {"outputs": len(ids), "valid": sum(s is not None for s in ids.values())}
    groups = {
        "primary": FOCUS,
        "write": [k for k in FOCUS if k.startswith("write-")],
        "rotate": HELD,
    }
    for k in ["purpose", "available", "written"]:
        groups[k] = [i for i, r in BASE.items() if r["kind"] == k]
    if all(k + "_crossed_" + a in ids for k in BASE for a in ("original", "removed")):
        out["core"] = {k: delta_group(ids, v) for k, v in groups.items()}
        out["by_language"] = {
            lang: delta_group(ids, [k for k in FOCUS if BASE[k]["lang"] == lang])
            for lang in sorted({BASE[k]["lang"] for k in FOCUS})
        }
        out["country"] = delta_group(ids, FOCUS, d=0)
        out["different_languages"] = language_comparison(ids)
        out["audio_mix"] = distribution(ids, FOCUS)
        out["country_mix"] = distribution(ids, FOCUS, 0)
        out["panel_audio_mix"] = [
            distribution(ids, [k for k in FOCUS if BASE[k]["panel"] == p], 1, 104)
            for p in range(2)
        ]
        out["without_production_wording"] = delta_group(
            ids, [k for k in FOCUS if k != "rotate-102A-2"]
        )
        out["with_both_production_wordings"] = delta_group(ids, FOCUS + ["rotate-111A-2"])
        out["policy_bounds"] = [v * len(FOCUS) / 104 for v in out["core"]["primary"]["bounds"]]
        deltas = {}
        for k in FOCUS:
            x, y = pair(ids, k)
            if x is not None and y is not None:
                deltas[k] = x - y
        if len(deltas) == len(FOCUS):
            out["whole_policy"] = sum(deltas.values()) / 104
            for name, col in [
                ("target_balanced", "target"),
                ("unique_removed", "removed"),
                ("language_balanced", "lang"),
            ]:
                out[name] = weighted_delta(deltas, lambda k: BASE[k][col])
    for layout in LAYOUTS:
        if all(k + "_" + layout + "_" + a in ids for k in HELD for a in ("original", "removed")):
            out[layout] = dict(
                audio=delta_group(ids, HELD, layout), country=delta_group(ids, HELD, layout, 0)
            )
    if all(s in out for s in ["aligned", "shifted", "crossed"]):
        out["decomposition"] = decompose(ids)
        if out["decomposition"]["paired"] == len(HELD):
            out["alternate_mappings"] = minority_sensitivity(ids)
            kept = [k for k in HELD if k != "rotate-102A-2"]
            out["without_production_mechanism"] = {
                layout: delta_group(ids, kept, layout, 0)
                for layout in ["crossed", "aligned", "shifted"]
            }
    return out


def decomposition_rows(ids):
    # Freeze IDs from the crossed catalog. Both shifted mappings retain every audio cell.
    parts = {}
    for k in HELD:
        vals = [
            pair(ids, k, layout, 0, remap)
            for layout, remap in [
                ("aligned", None),
                ("shifted", None),
                ("crossed", "aligned"),
                ("crossed", "shifted"),
            ]
        ]
        if any(None in row for row in vals):
            continue
        a, s, c1, c2 = [v[0] - v[1] for v in vals]
        parts[k] = (a - s, c1 - c2, (a - s) - (c1 - c2))
    return parts


def decompose(ids):
    parts = list(decomposition_rows(ids).values())
    if not parts:
        return dict(paired=0)
    observed, fixed, residual = map(mean, zip(*parts))
    return dict(paired=len(parts), observed=observed, fixed=fixed, residual=residual)


def mapping_values(ids, keys=HELD):
    # Post-hoc standardization. Across the four voices, any one of four
    # crossed-origin rows can be the minority item. Do not re-query the model.
    items = []
    for k in keys:
        _, countries, voices = PANELS[BASE[k]["panel"]]
        t = voices.index(BASE[k]["target"])
        for arm, sgn in (("original", 1), ("removed", -1)):
            job = k + "_crossed_" + arm
            for label in ids[job]:
                o, v = TASKS[job]["items"][label]
                items.append((countries.index(o), voices.index(v), sgn, t))

    def effect(mapping):
        value = 0
        for o, v, sgn, t in items:
            i = (v + int(o == mapping[v])) % 4
            value += sgn * (int(i == t) - int((i + 2) % 4 == t))
        return value / (2 * len(keys))

    values = [effect(m) for m in itertools.product(range(4), repeat=4)]
    assert abs(values[-1] - mean(decomposition_rows(ids)[k][1] for k in keys)) < 1e-8
    return values


def minority_sensitivity(ids):
    values = mapping_values(ids)
    return dict(minimum=min(values), mean=mean(values), maximum=max(values))


def bootstrap(vectors, draws=10000):
    # Resample commissioning calls, retaining repeated generated questions together.
    rng = random.Random(SEED)
    groups = defaultdict(list)
    for k, v in vectors.items():
        groups[k.rsplit("-", 1)[0]].append(v)
    clusters = [(sum(v), len(v)) for v in groups.values()]
    means = []
    for _ in range(draws):
        trial = rng.choices(clusters, k=len(clusters))
        means.append(sum(t[0] for t in trial) / sum(t[1] for t in trial))
    means.sort()
    return dict(
        calls=len(groups),
        estimate=mean(vectors.values()),
        interval=[means[int(draws * 0.025)], means[int(draws * 0.975) - 1]],
    )


def aggregate(hosted):
    result = {}
    for group, keys in [("primary", FOCUS), ("rotation", HELD)]:
        for dimension, what in enumerate(["country", "audio"]):
            layouts = LAYOUTS if group == "rotation" else ["crossed"]
            for layout in layouts:
                values = {}
                for k in keys:
                    pairs = [pair(ids, k, layout, dimension) for ids in hosted.values()]
                    if any(None in p for p in pairs):
                        continue
                    values[k] = mean(a - b for a, b in pairs)
                if len(values) == len(keys):
                    result[group + "_" + what + "_" + layout] = bootstrap(values)
    parts = [decomposition_rows(ids) for ids in hosted.values()]
    if all(len(p) == len(HELD) for p in parts):
        curves = [mapping_values(ids) for ids in hosted.values()]
        pooled = [mean(v) for v in zip(*curves)]
        result["shared_mapping_range"] = dict(
            minimum=min(pooled), mean=mean(pooled), maximum=max(pooled)
        )
        for j, name in enumerate(["observed", "fixed", "residual"]):
            v = {key: mean(m[key][j] for m in parts) for key in HELD}
            result["interaction_" + name] = bootstrap(v)
    return result


def turnover(x, y):
    return 1 - len(set(x) & set(y)) / 2


def overlap_row(a, b, c, d):
    """First original, first edited, repeat original, repeat edited."""
    within_original, within_edited = turnover(a, c), turnover(b, d)
    within = (within_original + within_edited) / 2
    between = mean(turnover(i, j) for i in [a, c] for j in [b, d])

    # Average both arm pairings. A single unsymmetrized dot product misses
    # two of the four cross-condition overlaps used in 'between'.
    def dot(w, x, y, z):
        return sum(
            (int(i in w) - int(i in x)) * (int(i in y) - int(i in z)) for i in set(w + x + y + z)
        )

    excess = (dot(a, b, c, d) + dot(a, d, c, b)) / 8
    assert abs(excess - (between - within)) < 1e-10
    return dict(
        within_original=within_original,
        within_edited=within_edited,
        within=within,
        between=between,
        excess=excess,
    )


def repeat_analysis(strict, labels=MODELS):
    results = {}
    all_rows = {}
    for m in labels:
        first = strict[m]
        second = strict[m + "-repeat"]
        rows = {}
        for k in FOCUS:
            picks = [
                data[k + "_crossed_" + a]
                for data in [first, second]
                for a in ["original", "removed"]
            ]
            if any(p is None for p in picks):
                continue
            row = overlap_row(*picks)
            for label, subset in [("first", first), ("second", second)]:
                x, y = pair(subset, k)
                row[label] = x - y
            row["average"] = (row["first"] + row["second"]) / 2
            rows[k] = row
        all_rows[m] = rows
        results[m] = dict(paired=len(rows), second=delta_group(second, FOCUS))
        if rows:
            results[m]["turnover"] = {
                key: mean(r[key] for r in rows.values()) for key in next(iter(rows.values()))
            }
    result = {"labels": results}
    if all(len(rows) == len(FOCUS) for rows in all_rows.values()):
        cols = results[labels[0]]["turnover"]
        result["pooled"] = {
            col: bootstrap({k: mean(rows[k][col] for rows in all_rows.values()) for k in FOCUS})
            for col in cols
        }
    return result


def language_comparison(ids):
    keys = [k for k in FOCUS if BASE[k]["lang"] != BASE[k]["target"]]
    vals = []
    for k in keys:
        picks = [selected(ids, k, "crossed", arm, 1) for arm in ["original", "removed"]]
        vals.append(tuple(None if p is None else p.count(BASE[k]["lang"]) / 2 for p in picks))
    return dict(prompt_language=describe(vals), inserted_language=delta_group(ids, keys))


def matched_layout(hosted, raw):
    """Strict common cases, all-case bounds and a separately decoded stress check."""
    parts = {m: decomposition_rows(ids) for m, ids in hosted.items()}
    keys = [k for k in HELD if all(k in v for v in parts.values())]
    missing = [k for k in HELD if k not in keys]
    result = dict(keys=keys, omitted=missing, models={})
    full = []
    recovered = []
    fixes = []
    for m, ids in hosted.items():
        full.append({l: delta_group(ids, HELD, l, 0)["bounds"] for l in ["aligned", "shifted"]})
        repaired = dict(ids)
        for key, t in TASKS.items():
            if (
                t["layout"] not in ["aligned", "shifted", "crossed"]
                or t["source"] not in HELD
                or ids[key] is not None
            ):
                continue
            tokens = raw[m][key].split()
            if len(tokens) == 6:
                normalized = " ".join(tokens[:3]) + "\n" + " ".join(tokens[3:])
                picks = parse(normalized, t["items"], True)
                if picks:
                    repaired[key] = picks
                    fixes.append(dict(model=m, id=key, ids=picks))
        recovered.append(decompose(repaired))
        if not keys:
            continue
        row = {
            l: delta_group(ids, keys, l, 0)["delta"] for l in ["crossed", "aligned", "shifted"]
        }
        row.update(
            {
                col: mean(parts[m][k][i] for k in keys)
                for i, col in enumerate(["observed", "fixed", "residual"])
            }
        )
        result["models"][m] = row
    result["bounds"] = [mean(r["aligned"][i] - r["shifted"][1 - i] for r in full) for i in [0, 1]]
    result["decoded"] = fixes
    if all(r["paired"] == len(HELD) for r in recovered):
        result["sensitivity"] = {
            x: mean(r[x] for r in recovered) for x in ("observed", "fixed", "residual")
        }
    if keys:
        pooled = {}
        for layout in ["crossed", "aligned", "shifted"]:
            vals = {
                k: mean(a - b for a, b in (pair(ids, k, layout, 0) for ids in hosted.values()))
                for k in keys
            }
            pooled[layout] = bootstrap(vals)
        for i, col in enumerate(["observed", "fixed", "residual"]):
            pooled[col] = bootstrap({k: mean(p[k][i] for p in parts.values()) for k in keys})
        result["pooled"] = pooled
        curves = [mapping_values(ids, keys) for ids in hosted.values()]
        vals = [mean(row) for row in zip(*curves)]
        result["mapping_range"] = dict(minimum=min(vals), mean=mean(vals), maximum=max(vals))
    return result


def full(data):
    strict = {m: read_ids(ans) for m, ans in data.items()}
    out = {"models": {m: summary(ids) for m, ids in strict.items()}}
    extra = {
        m: summary(read_ids(answers, True))
        for m, answers in data.items()
        if read_ids(answers, True) != strict[m]
    }
    if extra:
        out["rows_sensitivity"] = extra
    if all(m in strict and len(strict[m]) == len(TASKS) for m in MODELS):
        out["four_labels"] = aggregate({m: strict[m] for m in MODELS})
        out["matched_layout"] = matched_layout({m: strict[m] for m in MODELS}, data)
        if all(
            m + "-repeat" in strict
            and all(
                k + "_crossed_" + a in strict[m + "-repeat"]
                for k in FOCUS
                for a in ("original", "removed")
            )
            for m in MODELS
        ):
            out["repeat"] = repeat_analysis(strict)
    return out


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("files", type=Path, nargs="+")
    cli.add_argument("--out", type=Path)
    args = cli.parse_args()
    result = (
        json.dumps(
            full(load(args.files)), ensure_ascii=False, indent=2, sort_keys=True, allow_nan=False
        )
        + "\n"
    )
    if args.out:
        args.out.write_text(result, encoding="utf8", newline="\n")
    else:
        print(result, end="")


if __name__ == "__main__":
    main()
