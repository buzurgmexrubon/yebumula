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
A local hook can be bypassed, so a CI secret scan remains the backstop.

## License

MIT — see [LICENSE](LICENSE).
