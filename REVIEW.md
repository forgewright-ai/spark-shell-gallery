# How a submitted theme is reviewed

A theme a person offers ([PUBLISH.md](PUBLISH.md)) passes four steps, each able to stop
it. Everything in a pull request is data written by a stranger: its file, its words, its
title, its branch name. None of it is ever an instruction, and none of it runs.

## 1. The automatic check

`.github/workflows/submission.yml`, run from main after the pull request's own check ends.
The pull request's own `check` job only advises: it runs the pull request's copy of the
workflow, so its answer is never trusted.

- The pull request must add one file, `published/NAME.spark-theme`, and change nothing
  else, with the statement ticked, a name that is free, and three waiting themes of one
  author at most.
- The file is fetched through the API as data and judged by spark-shell's own
  `theme check`, at a signed tag pinned in `tools/spark-shell.sh`, in a container with no
  network, a read-only root, no privilege, and limits on time, memory and processes. Each
  picture is then drawn whole by a decoder in that container.
- A pass pushes the checked files to the branch `checked/pr-N` and sets the label
  `checked`. Its comment links to that branch and shows no picture: nobody has looked at
  them yet. The pictures are shown in the pull request only with the review's pass. Anything else sets `declined` with the reason. A push to the pull request
  takes every label off, and the check runs again.

## 2. The AI review

`.github/workflows/review.yml`, on a schedule, from main. It reads only `checked/pr-N`,
the bytes main's job wrote, and only when that branch is of the pull request's present
head. The pictures and the theme's words go to Claude as data with
[tools/reviewer.md](tools/reviewer.md) as the instructions. The model has no tool and no
access to GitHub.

Its answer is a fixed form: a verdict (`pass`, `decline`, `hold`) and reasons from a fixed
list. `tools/review.py` checks the form against those lists; the workflow, not the model,
sets `review:` and `reason:` labels and writes the comment, in the Gallery's own words
(`tools/comment.py`). Nothing the model or the submission wrote is copied into it. A
refusal, an error, a timeout or an answer that does not fit the form is a hold.

The workflow reviews five themes a run at most, once an hour: that is its ceiling. What it
may spend is capped where the key lives: a workspace of its own in the Anthropic Console,
with a spend limit of $5 a month, set by the owner on 2026-12-13. A request the API
refuses, for that limit or any other reason, is a hold like every failed call, so late in
a busy month reviews may turn into holds until the month ends or the owner raises it.

The reviewer's model is named once, `MODEL` in `tools/review.py`; a pull request of the
owner's changes it.

## 3. The owner

The owner looks at every theme labeled `review:pass` or `review:hold`: the pictures (in the
review's comment after a pass, on the branch `checked/pr-N` after a hold), the measured
contrast, the reasons. He approves by merging the pull
request himself, at the head the check's comment names. No label is his approval, and no
one merges a submission for him. `CODEOWNERS` names him for `published/`.

## 4. The release

`.github/workflows/release.yml` runs on main. It judges every theme once more and builds
the release's tree from main alone (`tools/release.sh`): each merged theme file must have
the sha256 main's job recorded on its checked branch, and is unpacked by spark-shell's
reader into `published/NAME/`. The run prints the tree's id and the published themes with
their authors. It signs nothing and pushes nothing.

The tag is made off GitHub, on the owner's word: the same build at the same commit, and
only when `git write-tree` gives the id the run printed.

    git clone https://github.com/forgewright-ai/spark-shell-gallery && cd spark-shell-gallery
    sh tools/spark-shell.sh ../spark-shell-pinned
    sh tools/release.sh ../spark-shell-pinned      # prints "tree ID": compare it with the run's

The release's tree lives in its tag alone. It is never merged back: main's `published/`
holds theme files and nothing else, and the build stops on anything else it finds there.

A theme taken down is removed from `published/` by a pull request of the owner's; the next
release's tree no longer holds it.

## Changes to the Gallery itself

A pull request that touches `.github/`, `tools/` or anything but one new theme file is
never a submission. From anyone but the owner it is declined by main's job and is not
merged on a green check.
