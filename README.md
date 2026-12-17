# PillowOS on memorybench

The adapter and settings behind PillowOS's LoCoMo results on [memorybench](https://github.com/supermemoryai/memorybench),
Supermemory's open benchmark harness (MIT). Everything here is what we ran, unchanged, so anyone can check it.

## Results

LoCoMo, all 10 conversations, 1,540 questions (categories 1-4). Judge: Mem0's 2025 LLM judge (`ACCURACY_PROMPT`, gpt-4o-mini),
as ported in memorybench. Answering model: Claude Sonnet 5.5, the reader of Supermemory's published run. memorybench at
commit `5d50af4`. One judge run each.

| | Score | Context given to the reader (median) |
|---|---|---|
| PillowOS | **94.7%** (1458/1540) | about 14.8K tokens |
| Full history (no memory system, control) | pending | about 24K tokens |
| Supermemory, published | 93.0% | about 4.8K tokens |

By type, PillowOS: single-hop 96.9%, multi-hop 95.0%, temporal 92.2%, open-domain 82.3%.

The control changes one thing: instead of PillowOS's retrieval, the reader is given the whole conversation, oldest
session first. Same questions, reader, prompt and judge.

Caveats: LoCoMo's judge is lenient (an answer on the same topic counts). Conversation 26 is Supermemory's tuning
conversation and conversation 30 ours; without both, PillowOS scores 94.3%. Differences under about one point are noise.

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
| `configs/` | the settings files of each run: full run, conversation-26 pilot, control |
| `install.py` | registers the provider in a memorybench checkout |

MIT licence. LoCoMo (Maharana et al., ACL 2024) is CC BY-NC 4.0 and is not included here.
