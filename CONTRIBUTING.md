# Contributing

Thanks for looking at this project. Issues and pull requests are welcome.

## Running the tests

```bash
PYTHONPATH=src python -m unittest discover -s tests
```

Python 3.9 or later. There are no third party dependencies, and contributions should keep it that way unless there is a strong reason.

## Guidelines

- Keep every formula visible and easy to check by hand. A result should always show the counts behind it.
- Add a test for any new calculation or flag.
- Use made up numbers in examples and tests. Never include real company or customer data.
- Keep the wording plain. Say what a number means and what a user can do about it.
