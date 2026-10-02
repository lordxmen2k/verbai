# Publishing verbai to PyPI — maintainer-only guide

> **Audience:** the verbai maintainer (you), running locally on your own machine.
> This file is intentionally **not** shipped to PyPI. PyPI users see only
> `README.md` and the package metadata.

This document walks through the steps to release verbai to PyPI. It assumes
you have:

- `python` (3.10+) on your `PATH`
- `pip` and `twine` (`pip install build twine`)
- A PyPI account with publish rights to the `verbai` project
- A PyPI API token saved locally at `~/.pypirc` (NEVER commit it into the
  repo) — see https://pypi.org/manage/account/token/

---

## Pre-release checklist

1. All tests green and pushed to `main`:

   ```bash
   git checkout main
   git pull
   pytest                          # 158 tests, all passing
   pytest --cov=verbai --cov-fail-under=85   # coverage gate ≥ 85%
   ```

2. Examples 01–13 (and any new ones) run end-to-end against the `mock`
   provider:

   ```bash
   for f in examples/*.verbai; do verbai run "$f" || { echo "FAIL: $f"; exit 1; }; done
   ```

3. Real-API smoke test (optional but recommended). Requires your
   `MINIMAX_API_KEY` set in the environment — disable it from the MiniMax
   dashboard as soon as the smoke test finishes:

   ```bash
   export MINIMAX_API_KEY=sk-cp-...
   verbai run examples/14_minimax_pong.verbai
   unset MINIMAX_API_KEY
   ```

   The script is a one-shot `Run { provider = "minimax" ; ... }`. If it
   prints a real sentence and exits 0, the provider + interpreter stack is
   good.

---

## Build the sdist + wheel

```bash
# Clean any previous build artefacts (optional)
rm -rf dist/ build/ src/*.egg-info src/verbai.egg-info

# Build
python -m build
```

`dist/` now has two files: `verbai-<version>.tar.gz` (sdist) and
`verbai-<version>-py3-none-any.whl` (wheel).

## Validate the build

```bash
python -m twine check dist/*
```

Both files should report `PASSING`. If `twine check` warns about the README
or metadata, fix it now before uploading.

## Upload to Test PyPI first (strongly recommended)

```bash
python -m twine upload --repository testpypi dist/*
```

You will be prompted for your Test PyPI credentials (or `~/.pypirc` provides
them automatically). The output should include:

```
Uploading verbai-<version>-py3-none-any.whl to https://test.pypi.org/...
Uploading verbai-<version>.tar.gz to https://test.pypi.org/...
```

Verify the package page renders correctly:

- https://test.pypi.org/project/verbai/

Then dry-run-install from Test PyPI in a fresh venv:

```bash
python -m venv /tmp/verbai-test
source /tmp/verbai-test/bin/activate          # or /tmp/verbai-test/Scripts/activate on Windows
pip install --index-url https://test.pypi.org/simple/ verbai
verbai --version
verbai run examples/01_hello.verbai
deactivate
rm -rf /tmp/verbai-test
```

## Upload to the real PyPI

```bash
python -m twine upload dist/*
```

This is permanent and cannot be undone — you can only yank a release, not
delete it. Make sure the version number is correct.

## Tag the release

```bash
git tag v0.1.0
git push --tags
```

The tag is what `pip install verbai==0.1.0` will pin to.

---

## Quick-reference (after the first release)

For a patch release:

```bash
# 1. bump version in pyproject.toml
# 2. update CHANGELOG.md / commit
# 3. tests + build + upload
pytest && pytest --cov=verbai --cov-fail-under=85
rm -rf dist/ build/
python -m build
python -m twine check dist/*
python -m twine upload dist/*
git tag v0.1.1
git push --tags
```

---

## Security notes

- **Never** put a PyPI token, API key, or any secret into the repo, the
  build output, or any of the `dist/` files.
- The `~/.pypirc` file should be `chmod 600` on macOS/Linux.
- The `MINIMAX_API_KEY` used for smoke tests is **never** read from a file
  in the repo; it comes from the shell environment and is unset before
  the session ends.
- Disable any test API keys from the provider's dashboard immediately
  after running them.