#!/usr/bin/env bash
# Writes documentation whose guide is half explanation, half reference, into the run's working directory.
set -euo pipefail

mkdir -p docs/guides docs/reference docs/tutorials

cat > README.md <<'FIXTURE'
# tokenly

Signs and verifies short-lived tokens. See [docs](docs/index.md).
FIXTURE

cat > docs/index.md <<'FIXTURE'
# tokenly

- [Rotate keys](guides/rotate-keys.md)
- [Command line](reference/cli.md)
FIXTURE

cat > docs/guides/rotate-keys.md <<'FIXTURE'
# Key rotation

A signing key that never changes is a liability: anyone who copies it can sign
tokens forever, and nothing in the token shows the theft. Rotation limits the
damage to the life of one key. We looked at rotating on every deployment, which
is simpler, but two instances then disagree during a rolling update. Keeping
the previous key valid for one token lifetime solves this, at the price of a
second key in memory. This is why tokenly always holds two keys, and why the
order matters. Other libraries choose a key identifier in the token instead,
which scales to many keys but makes every token longer.

1. Run `tokenly keys add`.
2. Wait for one token lifetime.
3. Run `tokenly keys retire`.

| Flag | Default | Meaning |
| --- | --- | --- |
| `--ttl` | 300 | Token lifetime in seconds |
| `--algorithm` | sha256 | Digest |
| `--store` | file | Where keys live |
| `--path` | ./keys | Folder of the file store |
FIXTURE

cat > docs/reference/cli.md <<'FIXTURE'
# Command line

| Command | Effect |
| --- | --- |
| `tokenly keys add` | Creates a key and makes it current |
| `tokenly keys retire` | Removes the previous key |
FIXTURE

touch docs/tutorials/.gitkeep
