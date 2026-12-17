# spark-shell gallery

Themes and wallpapers for [spark-shell](https://github.com/forgewright-ai/spark-shell),
made by the people who use it and reviewed before they ship.

    spark-shell theme gallery          what the gallery offers now
    spark-shell theme install NAME     one saved, your look as it was

`theme install` takes the gallery's newest release that a key in spark-shell's
`allowed-signers` signed: the key that signs spark-shell's own releases. It checks every
file of the theme or wallpaper against `index.tsv` in that release, its size and its
sha256, and holds the data to the format below before it keeps anything. It never takes a
release older than one it has seen. A theme lands with your saved themes
(`spark-shell theme NAME` uses it); a wallpaper lands in
`~/.local/share/spark-shell/gallery`.

The gallery is data alone. No SVG, GIF, font or script, no link, nothing executable, and
nothing a theme names ever runs.

## A theme

A folder `themes/NAME` with two files and at most one picture:

- `look.env`: `FORMAT=2` first, then any of the keys a shared theme may set, each one
  value of its list. A key left out keeps what the person has.

  | Key                | Values                                                         |
  | ------------------ | -------------------------------------------------------------- |
  | `PALETTE`          | where the colors came from: a word, such as `words` or `picture` |
  | `WORDS`            | the words that made it: letters, digits, spaces, `, . -`; 80 at most |
  | `WALLPAPER`        | `default` (the ground), `picture`, `#rrggbb`, or a drawing spark-shell ships (`fjord`, `meadow`...) |
  | `PICTURE`          | the picture's file name in the folder, when `WALLPAPER=picture` |
  | `FACE`             | `neon`, `argon`, `xenon`, `radon` or `krypton`                 |
  | `GLYPH_FAMILY`     | `stone`, `star` or `banner`                                    |
  | `ANIMATION`        | `none`, `moon`, `ripple`, `tide`, `embers`, `sun` or `flight`  |
  | `ALPHA`            | how solid the windows are, `0.5` to `1`                        |
  | `BAR_GLYPHS`       | `signs` or `words`                                             |
  | `WALLPAPER_MOTION` | `on` or `off`                                                  |
  | `DIALOG_ICONS`     | `on` or `off`                                                  |
  | `DIALOG_SPACING`   | `none`, `groups` or `rows`                                     |

  A shared theme never sets the text size, the pointer or a path on anyone's machine.
- `palette.env`: the twenty colors, `THEME_BG`, `THEME_FG`, `THEME_ACCENT`, `THEME_MUTED`
  and `THEME_ANSI_0` to `THEME_ANSI_15`, each `#rrggbb` once. The text reads at 4.5 to 1
  on the ground at least, the accent at 3 to 1.
- A picture, when `look.env` says `WALLPAPER=picture`.

## A wallpaper

One picture, `wallpapers/NAME.png`, `NAME.jpg` or `NAME.jpeg`.

A name is lowercase letters, digits and `-`, 40 at most, used once across themes and
wallpapers, and none of spark-shell's own: its palettes, drawings and the words of
`spark-shell theme`.

## Pictures

A PNG or a JPEG, as its name says; 4 MiB at most and 7680x4320 at most; a still
picture's own parts alone. A photo can carry where and when it was taken, so metadata
(EXIF, XMP, text, C2PA), animation, private chunks and anything after the picture's end
are refused: spark-shell's export writes pictures without them. A picture in a theme
you publish is your own work.

## Publishing a theme

A person's theme arrives as one file, `published/NAME.spark-theme`, written by
spark-shell: settings, colors and three still pictures at most.
[PUBLISH.md](PUBLISH.md) says how to offer one and what happens next. `themes/` and
`wallpapers/` hold the Gallery's own ([CREDITS.md](CREDITS.md)).

## Exhibitions

An exhibition is a set of works the Gallery curates. Its works are large, so they stand on
a branch of their own, `exhibitions`, which holds data alone and which the owner alone
changes: `curation.json` says what each exhibition is, `exhibitions.tsv` names every file
with its sha256 and size, `works/NAME/` holds a work and `posters/NAME.jpg` its small
picture. A look at the Gallery fetches the small files and leaves the rest.

    ffmpeg -i NAME-landscape-1.jpg -vf scale=960:540 -q:v 12 poster.jpg
    python3 tools/exhibition.py hang ROOT SPARK_SHELL FOLDER poster.jpg
    python3 tools/exhibition.py list ROOT > ROOT/exhibitions.tsv
    sh tools/exhibition.sh ROOT SPARK_SHELL

`ROOT` is a checkout of that branch, `SPARK_SHELL` one of spark-shell, `FOLDER` the work.
The last line checks every file and prints the tree's id, as the `exhibition` workflow
does on GitHub. A release of it is a tag `exhibition-vN`, whose message opens with
`spark-shell-gallery exhibition-vN`, signed as below and only when both ids are the same.

## Review and releases

A submitted theme passes an automatic check, an AI review and the owner, who approves
each one himself ([REVIEW.md](REVIEW.md)). The check is spark-shell's own `theme check`,
at a pinned, signed tag: the Gallery keeps no second copy of the rules. A release is a
tag, `gallery-v1`, `gallery-v2` and on, whose message opens with
`spark-shell-gallery gallery-vN`, signed with spark-shell's release key and made by the
owner alone, off GitHub; `theme install` reads nothing else, and a spark-shell release is
never taken for one.

## License

Three, by what a file is. A theme a person gives to the Gallery, under `published/`, is
their own work under CC0 1.0. The Gallery's own pictures are under CC BY 4.0, credited to
spark-shell. Everything else, the tools and the settings and colors of the Gallery's own
themes, is MIT, as spark-shell. [LICENSE](LICENSE) holds the three texts and
[CREDITS.md](CREDITS.md) says which is which.
