## Sign off your commits (DCO)

Every commit must certify the [Developer Certificate of Origin](https://developercertificate.org):
that you wrote it, or otherwise have the right to submit it under the
project's license. Sign off with `-s`, which adds a `Signed-off-by` line with
your name and email:

```bash
git commit -s -m "fix: handle an empty input"
```

The `DCO` check fails a pull request with an unsigned commit. To sign off
the commits of a branch already pushed:

```bash
git rebase --signoff origin/main
git push --force-with-lease
```

Commits made by the project's GitHub Apps (Renovate, the release App) are
exempt; merges made in GitHub's interface are signed off by GitHub.
