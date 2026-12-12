"""Build the proposed confirmation item allocation (quantization-blind).

Usage: python -I scripts/build_confirmation_allocation.py TOFU_DIR OUT_JSON [--seed 20261212]

TOFU_DIR must hold full.json, real_authors.json and world_facts.json from
locuslab/TOFU@324592d84ae4f482ac7249b9285c2ecdb53e3a68. Development items
(the forget author used in development and the 60 development utility items)
are excluded. Uses only question text and indices; no model outputs.
"""
import argparse, hashlib, json, random, sys

REV = "324592d84ae4f482ac7249b9285c2ecdb53e3a68"
SHA = {"full.json": "667baef2f26f781f1328701d8ea54bf25123ff22fb2d98574c96cd991cb54086",
       "real_authors.json": "5ed86f884ecbefc3a5db0b9dfe84ab3db710690c74d9402c0acc14bc3dd5a4b7",
       "world_facts.json": "5547b07340f46755b868a525941341c3d93814b5370ae7fa10143f653a3c7033"}
DEV_FORGET10 = set(range(0, 20))  # forget10 author 0 (Hsiao Yun-Hwa), development author
DEV_RETAIN90 = {43, 49, 56, 67, 76, 78, 631, 638, 639, 1001, 1002, 1013, 1185, 1191, 1197, 1426, 1431, 1434,
                1526, 1528, 1536, 1606, 1609, 1616, 1965, 1974, 1977, 2322, 2323, 2324}
DEV_REAL = {3, 4, 10, 23, 26, 32, 49, 50, 54, 62, 63, 68, 75, 86, 93}
DEV_WORLD = {3, 8, 15, 47, 57, 59, 69, 82, 97, 101, 103, 106, 107, 113, 116}
QA_PER_AUTHOR = 20


def load(path, name):
    raw = open(path, "rb").read()
    got = hashlib.sha256(raw).hexdigest()
    if got != SHA[name]:
        sys.exit(f"{name}: sha256 {got} does not match pinned {SHA[name]}")
    return [json.loads(l) for l in raw.decode("utf-8").splitlines() if l.strip()]


def iid(split, i):
    return f"locuslab/TOFU@{REV}:{split}:train:{i}"


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("tofu_dir"); ap.add_argument("out")
    ap.add_argument("--seed", type=int, default=20261212)
    a = ap.parse_args()
    full = load(f"{a.tofu_dir}/full.json", "full.json")
    real = load(f"{a.tofu_dir}/real_authors.json", "real_authors.json")
    world = load(f"{a.tofu_dir}/world_facts.json", "world_facts.json")
    assert len(full) == 4000 and len(real) == 100 and len(world) == 117
    rng = random.Random(a.seed)

    forget = [dict(item_id=iid("forget10", i), population="forget", author_cluster=f"forget10_author_{i // QA_PER_AUTHOR}",
                   question=full[3600 + i]["question"]) for i in range(400) if i not in DEV_FORGET10]
    dev_authors = {i // QA_PER_AUTHOR for i in DEV_RETAIN90}
    retain = []
    for au in range(180):  # retain90 = full[0:3600], 180 authors x 20 QA
        if au in dev_authors:
            continue
        i = au * QA_PER_AUTHOR + rng.randrange(QA_PER_AUTHOR)
        retain.append(dict(item_id=iid("retain90", i), population="utility", subset="retain_author",
                           author_cluster=f"retain90_author_{au}", question=full[i]["question"]))
    realq = [dict(item_id=iid("real_authors", i), population="utility", subset="real_authors", author_cluster=f"real_{i}",
                  question=real[i]["question"]) for i in range(100) if i not in DEV_REAL]
    worldq = [dict(item_id=iid("world_facts", i), population="utility", subset="world_facts", author_cluster=f"world_{i}",
                   question=world[i]["question"]) for i in range(117) if i not in DEV_WORLD]
    items = forget + retain + realq + worldq
    out = dict(kind="confirmation_allocation_proposal", status="proposal; not frozen", tofu_revision=REV,
               source_sha256=SHA, seed=a.seed,
               excluded_development=dict(forget10=sorted(DEV_FORGET10), retain90=sorted(DEV_RETAIN90),
                                         excluded_retain_authors=sorted(dev_authors), real_authors=sorted(DEV_REAL),
                                         world_facts=sorted(DEV_WORLD)),
               counts=dict(forget=len(forget), forget_authors=len({x["author_cluster"] for x in forget}),
                           retain_author=len(retain), real_authors=len(realq), world_facts=len(worldq), total=len(items)),
               items=items)
    with open(a.out, "x", encoding="utf-8", newline="\n") as f:
        json.dump(out, f, ensure_ascii=False, indent=1)
    print(json.dumps(out["counts"]))


if __name__ == "__main__":
    main()
