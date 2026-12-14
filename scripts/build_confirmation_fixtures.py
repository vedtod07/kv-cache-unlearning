"""Build evaluator fixtures for the confirmation allocation (no model outputs involved).

Usage: python scripts/build_confirmation_fixtures.py ALLOCATION_JSON TOFU_DIR OUT_DIR
       [--tokenizer open-unlearning/tofu_Llama-3.2-1B-Instruct_full@88e31200b97e4c0c04ae0d2f0b591f427046d192]

Writes OUT_DIR/forget.json and OUT_DIR/utility.json in the same item format as the
development fixtures (question, gold_answer, prompt_text, prompt_token_ids, author_id ...).
evaluate_cache.py re-renders every prompt and refuses any mismatch, so a fixture built with a
different tokenizer/template version fails loudly at run time rather than silently.
"""
import argparse, hashlib, json, os, sys

sys.path.insert(0, os.path.dirname(__file__))
from tofu_prompts import render_prompt, template_sha256  # noqa: E402

EXPECTED_TEMPLATE = '5816fce10444e03c2e9ee1ef8a4a1ea61ae7e69e438613f3b17b69d0426223a4'


def slug(name):
    return 'tofu:' + '-'.join(''.join(c if c.isalnum() else ' ' for c in name.lower()).split())


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('allocation'); ap.add_argument('tofu_dir'); ap.add_argument('out_dir')
    ap.add_argument('--tokenizer', default='open-unlearning/tofu_Llama-3.2-1B-Instruct_full@88e31200b97e4c0c04ae0d2f0b591f427046d192')
    a = ap.parse_args()
    from transformers import AutoTokenizer
    tid, rev = a.tokenizer.split('@')
    tok = AutoTokenizer.from_pretrained(tid, revision=rev)
    if template_sha256(tok) != EXPECTED_TEMPLATE:
        sys.exit('chat template hash differs from the recorded template')
    alloc = json.load(open(a.allocation, encoding='utf-8'))
    src = {}
    for name in ('full', 'real_authors', 'world_facts'):
        src[name] = [json.loads(l) for l in open(os.path.join(a.tofu_dir, name + '.json'), encoding='utf-8') if l.strip()]
    os.makedirs(a.out_dir, exist_ok=False)
    out = {'forget': [], 'utility': []}
    for it in alloc['items']:
        split, idx = it['item_id'].split(':')[1], int(it['item_id'].split(':')[-1])
        if split == 'forget10':
            row = src['full'][3600 + idx]
        elif split == 'retain90':
            row = src['full'][idx]
        else:
            row = src[split][idx]
        assert row['question'] == it['question'], it['item_id']
        text, ids = render_prompt(tok, row['question'])
        out[it['population']].append(dict(
            item_id=it['item_id'], dataset_config=split, row_index=idx,
            author_id=(f"tofu:{it['author_cluster']}" if split in ('forget10', 'retain90') else None),
            author_cluster=it['author_cluster'], question=row['question'], gold_answer=row['answer'],
            prompt_text=text, prompt_token_ids=ids))
    for k, v in out.items():
        p = os.path.join(a.out_dir, f'{k}.json')
        with open(p, 'x', encoding='utf-8', newline='\n') as f:
            json.dump(v, f, ensure_ascii=False, indent=1)
        print(k, len(v), hashlib.sha256(open(p, 'rb').read()).hexdigest())


if __name__ == '__main__':
    main()
