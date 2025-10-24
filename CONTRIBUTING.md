# Contributing

Thank you for considering contributing to **aiogram-telemetry**!

## Getting Started

1. Fork the repository and clone your fork.
2. Create a virtual environment using Python 3.10+.
3. Install dependencies:
   ```bash
   pip install -e .[postgres]
   pip install -r examples/basic_bot/requirements.txt
   ```
4. Run linters and tests:
   ```bash
   ruff check .
   black --check .
   mypy .
   pytest
   ```

## Pull Requests

* Open an issue first for significant changes.
* Write tests for new functionality.
* Update documentation when appropriate.
* Ensure commits are signed-off if required by your workflow.

## Code Style

We use [Black](https://github.com/psf/black) for formatting, [Ruff](https://github.com/astral-sh/ruff) for linting, and `mypy` for static typing.
