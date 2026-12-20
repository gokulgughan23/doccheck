# doccheck

Find broken Python examples in Markdown docs, **without running them**.

```
$ doccheck docs/
docs/training/lcm_distill.md:224: undefined name 'pipe' (did you mean 'pipeline'?)
docs/training/kandinsky.md:271: undefined name 'negative_prompt'

2 problem(s) found in 340 code block(s) (120 skipped: excerpts or not valid Python)
```

## Why

Code examples in docs break quietly: a variable gets renamed in one line but not the next, an import goes missing. Nobody notices, because nothing runs the docs.

Tools like [pytest-codeblock](https://pypi.org/project/pytest-codeblock/) and [markdown-pytest](https://pypi.org/project/markdown-pytest/) catch this by **executing** examples. That doesn't work for machine-learning docs, where examples download multi-GB models, need a GPU, or use placeholders like `"your-username/your-model"`.

doccheck reads the examples instead of running them, so it works on any docs, with no GPU, no downloads and no setup.

## Install

```bash
pip install git+https://github.com/gokulgughan23/doccheck.git
```

## Usage

```bash
doccheck docs/            # check every .md file in a folder
doccheck README.md        # or specific files
```

It exits with code 1 when it finds problems, so you can use it in CI.

## How it works

1. Finds every ```` ```py ```` / ```` ```python ```` block in your Markdown files.
2. Checks each **complete example** (a block with at least one import) using [pyflakes](https://github.com/PyCQA/pyflakes) for names that are used but never defined.
3. Names defined in earlier blocks on the same page count as defined, because docs often split one example across several blocks.
4. Blocks without imports are treated as excerpts from a bigger script and skipped, and blocks that aren't valid Python (pseudo-code, shell output) are skipped too.

## Limitations

- Placeholders such as `output_dir` that the reader is expected to fill in are reported. Check each result before reporting it upstream.
- Only Markdown (`.md`) for now; reStructuredText is not supported yet.

## License

MIT
