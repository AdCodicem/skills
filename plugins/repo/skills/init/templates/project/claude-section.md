## Issues and milestones

- `docs/roadmap.md` is the reference for the milestones; the Tracking workflow
  mirrors it to GitHub. Change the roadmap or a specification in
  `docs/milestones/`, never a milestone or a label on GitHub, because the next
  run puts it back.
- Labels come from `.github/labels.json`: `slice` for a slice of the milestone
  the issue is filed under, `debt` for a defect or missing piece recorded
  rather than fixed on the way, `review` for a milestone review or a finding it
  kept, `maintainer` for what only the maintainer can do (a setting, an
  account), plus the `area: *` labels. Add a label to that file, not on GitHub.
- File every issue under the milestone that will close it; one filed under no
  milestone goes stale after 60 days.
- Write dependencies in the issue body, one line each: `Blocked by: #12, #13`
  and `Blocks: #20`. The workflow turns them into GitHub's dependencies; never
  set those by hand.
- A pull request says `Closes #12` for each issue it completes and `Refs #12`
  for one it only advances; commits carry the same `Refs #12` footer.
- A milestone closes when its row says `done`, after its review slice
  (`docs/milestone-review.md`); a release does not close anything.
