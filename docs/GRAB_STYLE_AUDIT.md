# Grab style audit (layout reference only)

Source: 36 screenshots in ~/Downloads/Grab (IMG_5757 to IMG_5792), 1170 x 2532 px = 3x, 390 pt wide.
Method: text heights read with OCR (cap/ascender height / 0.73 = font size) plus looking at IMG_5770, 5781, 5762.
Accuracy: about +/- 1 pt. Screenshots may be taken with a larger iPhone Text Size setting (open question, see below).

## Text sizes measured in Grab (pt)
| Where Grab uses it | Grab (approx) | Ours today (role, size) |
|---|---|---|
| Tab bar labels, small captions | 12 | caption 12 |
| Dates, links ("Rebook"), subtitles | 15 | body 14 |
| Row titles, card titles, list rows | 17 | large 16 |
| Section headings ("Recent", "For more value") | 18 to 20, bold | title 18 |
| Screen title ("Activity") | 26, bold | headline 24 |

Patch 274 (2026-12-18) moved our scale to 12 / 15 / 17 / 20 / 26 to match the table above.

## Other styling seen in Grab (approx, pt)
- Screen side padding 16. Cards: radius about 16, 1 px light grey border, soft shadow on the Profile card.
- Chips and buttons: full pill, about 40 high. List rows about 52 apart. Tab bar icons about 24.

## Fonts
- Grab headings use a rounded geometric display font (single-storey "a"); body text looks like a neutral sans.
- Ours: default family is the phone's system font (token `defaultTypography.family = 'system'`).

## Open
- Is the iPhone Text Size above default when the screenshots were taken? Grab sizes sit about 7% above ours (15 vs 14, 17 vs 16, 26 vs 24), which is what a one-step larger Text Size would do.
- Grab's heading font licence is unchecked.

## Controls measured by eye (IMG_5770, 5781; 3x pixels / 3, +/- 1 pt)
| Control | Grab | Ours (tokens.sizes) |
|---|---|---|
| History pill (top right of Activity) | about 40 high | chip 36 |
| Small chips and the Profile pill | about 31 high | chip 36, buttonSmall 32 |
| List row spacing | about 52 | listRow 52 (matches) |
| Card corner | about 16 | radius.lg 16 (matches) |
| Tab bar icon | about 20 wide | tabIcon 24 |
| Tab bar label | 12 | caption 12 (matches) |

## Font licence search (2026-12-18)
Web search found no licence statement from Grab for its heading font. One listing only notes that Grab is a trademark of GrabTaxi Holdings Pte Ltd. Not used, because the licence is unknown.

## Controls decision (2026-12-18)
No control size was changed. Grab's pills are not one size (Profile and Member's benefits about 31, History about 40), the search bar is 40 (matches ours), and a tab icon seen by eye is the drawn shape, not its box. Change a control only when one specific screen looks wrong next to its Grab screenshot.
