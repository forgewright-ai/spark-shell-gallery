# Publishing a theme

Anyone can offer a theme they made to the Gallery. It reaches other people after four
steps, each able to stop it: an automatic check, an AI review, the owner's approval, and a
release signed with spark-shell's release key.

Publishing is public. Your GitHub name is shown as the theme's author, you state that the
theme is your own work, and you give it to the public domain under
[CC0 1.0](LICENSE). CC0 gives up copyright alone: a theme must not show anyone else's
logo, brand, character or face.

## How

1. In spark-shell, open a theme of yours in Home and choose "publish to the Gallery". It
   says what will happen, writes `NAME.spark-theme` to your downloads folder and opens
   this repository's upload page. In a terminal, `spark-shell theme export NAME
   spark-theme` writes the same file, and `spark-shell theme check FILE` judges it the way
   the Gallery will.
2. On the [upload page](https://github.com/forgewright-ai/spark-shell-gallery/upload/main/published),
   add that one file and propose the change. GitHub makes the pull request for you.
3. Tick the statement in the pull request: my own work, CC0 1.0, no one else's marks or
   faces.

spark-shell sends nothing itself and holds no account: the pull request is yours, made in
your browser.

## What a published theme holds

Settings, colors and still pictures. Nothing that moves and nothing that runs.

- One file in the pull request, `published/NAME.spark-theme`, and no other change.
- `NAME` is lowercase letters, digits and `-`, 40 at most, and not taken: by a theme, a
  wallpaper or a work of the Gallery, by another published theme, or by spark-shell.
- The settings a shared theme may set (the table in the [README](README.md)) and the
  twenty colors.
- Three still pictures at most: the theme's picture, one for a wide screen
  (`NAME-landscape-1`) and one for a turned screen (`NAME-portrait`). Each is a PNG or a
  JPG, 4 MiB and 7680x4320 at most, with no metadata. The export writes them that way.
- No animated wallpaper, no dialog animation, no font, no variant file. A theme file of
  yours that holds one still installs from a file on a friend's machine; it is not
  published.

At most three themes of one author wait at a time.

## What happens next

Follow it on your pull request:

| Label | It means |
| --- | --- |
| `checked` | The automatic check passed. Its comment says the contrast it measured and links to the files it checked. |
| `declined` | The automatic check declined it. Its comment says why. Push a fixed file to the same pull request and it is checked again. |
| `review:pass` | The AI review found nothing against it, and its comment shows the pictures. The owner looks next. |
| `review:hold` | The AI review could not decide. The owner looks and decides. |
| `review:decline` | The AI review declined it, with the reasons. |

A new push takes the labels off and starts again. The owner approves each theme himself by
merging it; a label is never his approval. A merged theme appears in spark-shell's Gallery,
with your name, at the next release.

## Taking a theme down

Open an issue from the account that published it and name the theme. The next release
drops it and spark-shell stops showing it. A copy someone already kept stays theirs: that
is what CC0 means.
