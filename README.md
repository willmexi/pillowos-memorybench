# PillowOS on memorybench

The adapter and settings behind PillowOS's LoCoMo results on [memorybench](https://github.com/supermemoryai/memorybench),
Supermemory's open benchmark harness (MIT). Everything here is what we ran, unchanged, so anyone can check it. Results on LoCoMo and LongMemEval-M.

## Results

LoCoMo, all 10 conversations, 1,540 questions (categories 1-4). Judge: Mem0's 2025 LLM judge (`ACCURACY_PROMPT`, gpt-4o-mini),
as ported in memorybench. Answering model: Claude Sonnet 5.5, the reader of Supermemory's published run. memorybench at
commit `5d50af4`. One judge run each.

| | Score | Context given to the reader (median) |
|---|---|---|
| PillowOS | **94.7%** (1458/1540) | about 14.8K tokens |
| Full history (no memory system, control) | 94.9% (1461/1540) | about 24K tokens |
| Supermemory, published | 93.0% | about 4.8K tokens |

By type, PillowOS: single-hop 96.9%, multi-hop 95.0%, temporal 92.2%, open-domain 82.3%.

On the same questions PillowOS alone is right 22 times and full history alone 25 times: a tie, with PillowOS giving the reader about 40% fewer tokens. Under a strict judge: 90.9% vs 91.1%.

The control changes one thing: instead of PillowOS's retrieval, the reader is given the whole conversation, oldest
session first. Same questions, reader, prompt and judge.

Caveats: LoCoMo's judge is lenient (an answer on the same topic counts). Conversation 26 is Supermemory's tuning
conversation and conversation 30 ours; without both, PillowOS scores 94.3%. Differences under about one point are noise.

## LongMemEval-M

All 500 questions. Each has its own history of about 475 sessions, 1.2M tokens (median); 605M tokens in all, too long
for any reader to take whole. Judge: the authors' (gpt-4o-2024-08-06 with their per-type prompts). Answering model: Claude
Sonnet 5.5. PillowOS in its search-only form (no dreaming), nothing tuned on M. `protocol verify` and `protocol audit` pass.

| | Score |
|---|---|
| PillowOS, search only | **87.0%** (435/500); task-averaged 88.4%; abstention 93.3% |

By type: single-session user 97.1%, single-session assistant 94.6%, knowledge update 92.3%, temporal 83.5%, preference
83.3%, multi-session 79.7%. The reader was given a median of 17.6K tokens a question, about 1.5% of the history.

memorybench ships LongMemEval-S only; `longmemeval-m.patch` (applied by `install.py`) adds the M file, pinned by sha256,
and a loader that reads its 2.7 GB in chunks. Run with `configs/lme-m-pillow.toml`. Loading M embeds about 3.4M texts
(about $100 of Gemini embeddings and 3-4 hours on our setup).

## Check it yourself

```bash
git clone https://github.com/supermemoryai/memorybench && cd memorybench && git checkout 5d50af4 && bun install
python3 ../pillowos-memorybench/install.py .        # adds the `pillow` provider
bun run src/index.ts protocol fetch --source locomo # the dataset, checked by sha256
bun run src/index.ts protocol fetch --source mem0_locomo_judge
bun run src/index.ts protocol fetch --source mem0_locomo_support
```

**Re-run the control** (needs OpenAI and Anthropic keys in `.env.local`, about $85):

```bash
python3 ../pillowos-memorybench/server/fullhistory.py --port 8091 &
PILLOW_URL=http://127.0.0.1:8091 bun run src/index.ts run -p pillow -c ../pillowos-memorybench/configs/locomo-fullhistory.toml -r fullhistory
bun run src/index.ts protocol verify fullhistory
```

**Re-run PillowOS**: the same command with `configs/locomo-pillow.toml` and `PILLOW_URL` pointing at a PillowOS endpoint.
The engine is not open source yet; for an endpoint to test against, open an issue.

**Check our recorded runs**: we share the run folders (every question, what was retrieved, the answer and the judge's
verdict; keys are redacted) on request. They contain LoCoMo text (CC BY-NC 4.0), so they are not posted here. With a
folder in `data/runs/`, `protocol verify <run>` recomputes the score from the recorded judge calls, `protocol audit <run>`
checks for answer leakage and judge-prompt changes, and `protocol report <run>` writes a page per question.

## Files

| | |
|---|---|
| `provider/index.ts` | memorybench provider: posts each session to `/add`, asks `/sleep` once a conversation is in, sends each question to `/search` |
| `server/fullhistory.py` | the control: the same four routes, returning the whole conversation (Python standard library only) |
| `configs/` | the settings files of each run: LoCoMo full run, conversation-26 pilot, control; LongMemEval-M |
| `install.py` | registers the provider in a memorybench checkout and applies `longmemeval-m.patch` |
| `longmemeval-m.patch` | adds LongMemEval-M to memorybench |

MIT licence. LoCoMo (Maharana et al., ACL 2024) is CC BY-NC 4.0 and is not included here.
