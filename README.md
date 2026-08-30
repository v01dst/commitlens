<div align="center">

<img src="assets/banner.svg" width="100%" alt="commitlens banner">

# commitlens

**Conventional-commit suggestions from your staged diff. Zero AI, zero API keys.**

[![CI](https://github.com/v01dst/commitlens/actions/workflows/ci.yml/badge.svg)](https://github.com/v01dst/commitlens/actions/workflows/ci.yml)
[![License: MIT](https://img.shields.io/badge/license-MIT-green.svg)](LICENSE)
![python](https://img.shields.io/badge/python-3.9%2B-blue)
![zero dependencies](https://img.shields.io/badge/dependencies-0-brightgreen)

</div>

## ✨ Why commitlens?

AI commit-message generators need API keys, network round-trips, and money — and they hallucinate. commitlens reads your staged diff and applies **deterministic heuristics**: file paths, new/deleted files, added definitions, fix/feat keywords, churn ratios. Same diff → same message, every time, offline, in milliseconds.

- 🏷️ **Type detection** — feat / fix / docs / test / chore / refactor / perf
- 🎯 **Scope inference** — from the shared top-level directory
- ✍️ **Subject mining** — pulls `def`/`fn`/`class` names from added lines
- 📎 **Body bullets** — per-file `+add −del` summary
- 🪝 **Hook mode** — `--hook` plugs into `prepare-commit-msg`
- 📦 **Zero dependencies, zero AI** — stdlib only, fully offline

## 🖼️ Showcase

```bash
commitlens            # analyzes your staged diff
```

<img src="assets/screenshot-suggest.svg" alt="commitlens suggestion" width="70%">

## 📦 Install

```bash
pip install git+https://github.com/v01dst/commitlens
# or from source
git clone https://github.com/v01dst/commitlens && cd commitlens && pip install .
```

## 🚀 Usage

```bash
git add -A
commitlens                    # suggestion from staged diff
commitlens --all              # analyze unstaged work instead
commitlens --copy             # print just the message for $(...)
git commit -m "$(commitlens --copy)"
commitlens --json             # structured output for scripts
```

### Hook mode (auto-fill `git commit`)

```bash
echo 'commitlens --hook "$1"' > .git/hooks/prepare-commit-msg && chmod +x .git/hooks/prepare-commit-msg
```

## 🧠 How the heuristics work

| Signal                              | Result        |
| ----------------------------------- | ------------- |
| all files under tests/ / *_test.*   | `test`        |
| only .md/.rst/docs paths            | `docs`        |
| only lock/config/yaml/json          | `chore`       |
| fix/bug/crash keywords in removed lines | `fix`     |
| new files or added definitions      | `feat`        |
| rename/extract keywords, no new API | `refactor`    |
| perf/cache keywords with net deletion | `perf`      |

## ⚙️ Options

| Flag      | Description                                  |
| --------- | -------------------------------------------- |
| `--all`   | analyze the unstaged diff                    |
| `--repo`  | repository path (default `.`)                |
| `--copy`  | print only the raw commit message            |
| `--json`  | full structured output                       |
| `--hook`  | `prepare-commit-msg` mode (appends to $1)    |
| `--color` | `always \| auto \| never`                    |

## 🛠️ Development

```bash
python3 -m unittest discover -s tests   # 13 tests, pure functions
```

## 🗺️ Roadmap

- [ ] breaking-change detection (`!`, `BREAKING CHANGE`)
- [ ] multi-commit split suggestions
- [ ] repo-specific style learning (mimic past messages)
- [ ] pre-commit framework plugin

## 🤝 Contributing

PRs welcome — heuristics must stay deterministic and stdlib-only.

## 📄 License

[MIT](LICENSE) © 2026 v01dst
