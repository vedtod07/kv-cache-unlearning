"""Which positions are read from INT4 storage at a given residual length? (residual decision, 14 Dec)

Usage: python scripts/residual_quantized_positions.py --model full=ID@REV --fixture FIXTURE.json --item 0 \
       --residuals 128 1 --out positions.json

Uses a development item only. It instruments layer 0 of transformers 5.5.4 QuantizedCache (HQQ INT4,
group 64, axes 1/1) during greedy generation of up to 64 tokens. For every update call after prefill it
records how many positions the attention read through _dequantize (INT4 storage), and how many of those
are answer positions (index >= prompt length). It also records every _quantize call (flush) with its
length. This verifies the reading that at residual 128 only prompt K/V is stored in INT4.
"""
import argparse, json, os, sys

sys.path.insert(0, os.path.dirname(__file__))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--model', required=True); ap.add_argument('--fixture', required=True)
    ap.add_argument('--item', type=int, default=0); ap.add_argument('--residuals', type=int, nargs='+', default=[128, 1])
    ap.add_argument('--max_new_tokens', type=int, default=64); ap.add_argument('--out', required=True)
    a = ap.parse_args()
    import torch
    from transformers import AutoModelForCausalLM, QuantizedCache
    role, spec = a.model.split('=')
    mid, rev = spec.split('@')
    item = json.load(open(a.fixture, encoding='utf-8'))[a.item]
    dev = 'cuda' if torch.cuda.is_available() else 'cpu'
    model = AutoModelForCausalLM.from_pretrained(mid, revision=rev, dtype=torch.float32).to(dev).eval()
    ids = torch.tensor([item['prompt_token_ids']], device=dev)
    plen = ids.shape[1]
    out = dict(model=a.model, item_id=item['item_id'], prompt_len=plen, residuals={})
    for res in a.residuals:
        cache = QuantizedCache(backend='hqq', config=model.config, nbits=4, residual_length=res,
                               q_group_size=64, axis_key=1, axis_value=1)
        layer = cache.layers[0]
        log = dict(flush_lengths=[], reads=[])
        q0, dq0, up0 = layer._quantize, layer._dequantize, layer.update
        cur = {}

        def quantize(t, axis, _q=q0):
            log['flush_lengths'].append(int(t.shape[-2]))
            return _q(t, axis=axis)

        def dequantize(t, _dq=dq0):
            r = _dq(t)
            cur.setdefault('n', []).append(int(r.shape[-2]))
            return r

        def update(k, v, *args, _u=up0, **kw):
            cur.clear()
            ret = _u(k, v, *args, **kw)
            if cur.get('n'):
                n = cur['n'][0]
                log['reads'].append(dict(total_len=int(ret[0].shape[-2]), int4_positions=n,
                                         int4_answer_positions=max(0, n - plen)))
            return ret

        layer._quantize, layer._dequantize, layer.update = quantize, dequantize, update
        with torch.no_grad():
            gen = model.generate(ids, attention_mask=torch.ones_like(ids), past_key_values=cache, do_sample=False,
                                 max_new_tokens=a.max_new_tokens, pad_token_id=128009)
        n_new = gen.shape[1] - plen
        reads = log['reads']
        out['residuals'][str(res)] = dict(
            new_tokens=int(n_new), flushes=len(log['flush_lengths']), flush_lengths=log['flush_lengths'],
            steps_reading_int4=len(reads),
            max_int4_answer_positions=max((r['int4_answer_positions'] for r in reads), default=0),
            steps_with_int4_answer_positions=sum(r['int4_answer_positions'] > 0 for r in reads),
            first_reads=reads[:6])
    with open(a.out, 'x', encoding='utf-8') as f:
        json.dump(out, f, indent=1)
    print(json.dumps({k: {x: v[x] for x in ('new_tokens', 'flushes', 'max_int4_answer_positions',
                                             'steps_with_int4_answer_positions')} for k, v in out['residuals'].items()}))


if __name__ == '__main__':
    main()
