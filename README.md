# Groundcheck

[Try the live checker](https://groundcheck-v1.vercel.app) · [Open a terminal in GitHub Codespaces](https://codespaces.new/786-aquib/groundcheck-v1)

The live demo runs the same checker on Vercel. Choose a sample or paste your own document and response, then click **Check claims**. Use non-sensitive text only. The server may take a few seconds to load MiniLM. For private documents, use the local CLI below.

Codespaces requires GitHub sign-in and uses your Codespaces allowance. Run the demo command below in its terminal. If uv is missing, install it with `python -m pip install uv`.

Check an AI answer against a short English policy. Each claim gets a verdict, a reason and, where available, the original policy passage.

## Try it

From the repository root with [uv](https://docs.astral.sh/uv/) installed, run

```sh
uv run python -m groundcheck --demo
```

Each demo shows the original document, a customer question for context, the sample LLM response and the checks. The checker only receives the document, response and any required facts. PASS means the verdicts and omissions match the hand-written expectations, even when the response contains errors. The text demo exits with code 1 on a mismatch. Use `--demo --json` for raw reports.

The first run installs Python dependencies and downloads about 315 MiB of model assets from Hugging Face. No API key or GPU is needed. Inference runs locally. After setup you can run offline with `HF_HUB_OFFLINE=1 uv run --offline python -m groundcheck --demo`.

To check your own UTF-8 files, run

```sh
uv run python -m groundcheck --reference policy.txt --answer answer.txt \
  --require "Items must be unused." --json
```

Repeat `--require` for each fact the customer needs. Omit `--json` for terminal output. Only supported answer claims count toward coverage. A missing fact means coverage could not be verified. The caller chooses required facts because the checker has no customer question.

## Example

For the mixed case in [examples/cases.json](examples/cases.json), the policy requires unused items in their original packaging and says refunds take 7 days.

| Answer claim | Verdict | Why |
| --- | --- | --- |
| Items must be unused | SUPPORTED | Direct policy match |
| shipping is free. | UNSUPPORTED | No shipping terms found |
| Refunds take 2 days. | CONTRADICTED | The same statement specifies 7 days |

The packaging requirement is missing. Unsupported means there is insufficient evidence to decide, including when evidence conflicts.

## How it works

1. [Text rules](groundcheck/text.py) split sentences and some coordinated clauses. They also identify explicit negation, quantities and common qualifiers.
2. [Checker](groundcheck/checker.py) examines every claim against every passage. This costs more than retrieving a few matches but keeps conflicting passages visible. Exact matches, reversed negation and simple integer changes in otherwise identical statements have deterministic outcomes. Unresolved numeric differences trigger abstention.
3. [MiniLM](groundcheck/model.py) scores remaining pairs using the policy as premise and claim as hypothesis. The [pinned model](https://huggingface.co/cross-encoder/nli-MiniLM2-L6-H768/tree/b95119ce93d3e065de6214e38cd4a97b0f2f2c6d) runs through ONNX Runtime. A replacement only needs to implement the Inference protocol.
4. Model verdicts require a 0.90 score. Contradictions also require 60% shared terms relative to the longer term set. A qualifier check can veto support. These thresholds are heuristics. Conflicting decisive results produce UNSUPPORTED with both passages. For an unsupported result a quoted passage can be a near match.

## Verification

```sh
uv run pytest -q
uv run ruff check
uv run ruff format --check
```

The tests use both an intentionally overconfident fake and the actual model. On the five included examples, 7/7 claims matched the hand labels, both supported predictions were correct and there were zero false supports. The mixed case also identified the omitted packaging requirement. These examples guided development and are too small to estimate accuracy on new policies.

## Where it fails

- A shared subject can hide multiple claims. “Delivery is fast and free” stays together. Cross-sentence exceptions and pronouns can lose their context.
- The numeric guard abstains on “1 week” versus “7 days” and may miss a contradiction when a deadline is paraphrased.
- Qualifier words like “for” can block a valid paraphrase. The model can still miss restrictions or misread unrelated requirements as conflicts.
- Model pairs above 512 tokens are skipped without truncation. Long documents also make exhaustive comparisons expensive.

My next change would be to collect a separate set of labelled policy questions with exceptions, numeric bounds and paraphrases. I would tune the thresholds on a development split and measure false supports and missed valid claims on a held-out split.

## Hosting

Run `sh web/stage.sh` to copy the CLI package, examples and web adapter into `.deployment/`. Deploy that directory with the Vercel CLI. The deployment is manual. The web endpoint limits request size, passage comparisons and required facts to keep each run small.
