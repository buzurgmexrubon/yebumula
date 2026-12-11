# yebumula

An open-source AI agent.

Status: early development — the design is being written.

## Development

Enable the repository git hooks once per clone — they block keys, tokens and
`.env` files from being committed:

```sh
git config core.hooksPath .githooks
```

This replaces `.git/hooks` for this clone; keep any other hooks inside `.githooks/`.
A local hook can be bypassed, so the same scan runs in CI
(`.github/workflows/docs.yml`) together with the docs checks and the hook tests.

## License

MIT — see [LICENSE](LICENSE).
