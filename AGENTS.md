# Checks

Run only checks relevant to the change. Skip lint and tests for prose-only edits, and run Molecule only for roles whose behavior changed.

From the repository root:

```sh
uv run yamllint .
uv run ansible-lint
```

From the relevant `roles/` subdirectory, run `uv run molecule test --all`.
