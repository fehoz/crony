# crony
Cron schedules are write-once, read-never: crony takes one of those five-field lines and tells you, in plain English, what it does and when it will fire next.

## At a glance

- Paste `*/15 9-17 * * mon-fri` and read the sentence it produces.
- Look at the ten upcoming run times, listed in your local time.
- If the expression is wrong, the exact field and reason appear in red under the box while you type.
- Keep the ones you reuse in a saved list.

## Syntax reference

The five fields, left to right:

| Field | Allowed values | Names accepted |
| --- | --- | --- |
| minute | 0-59 | none |
| hour | 0-23 | none |
| day of month | 1-31 | none |
| month | 1-12 | jan to dec |
| day of week | 0-7 (0 and 7 are Sunday) | sun to sat |

Each field can be written as:

| Form | Meaning | Example |
| --- | --- | --- |
| `*` | every value | `* * * * *` |
| `a-b` | an inclusive range | `9-17` |
| `a,b,c` | a list | `1,15` |
| `*/n` | every n-th value across the range | `*/10` |
| `a-b/n` | every n-th value inside a range | `0-30/10` |
| `a/n` | from a up to the maximum, every n | `5/20` |

Ranges, lists and steps can be mixed in a single field: `1-5,10,20-30/5` is legal. The macros `@yearly`, `@annually`, `@monthly`, `@weekly`, `@daily`, `@midnight` and `@hourly` are expanded before parsing.

## The day-of-month trap

When both the day-of-month and the day-of-week fields are restricted, classic cron fires on days matching either one, not both. `0 0 13 * fri` runs on every Friday and also on every 13th. crony follows that rule and adds a reminder to the explanation line whenever it applies, since it surprises almost everyone the first time.

## Checking a schedule before you deploy it

A good habit is to read the English sentence out loud and ask whether it matches what you meant. Mistakes tend to cluster in two places. The first is the minute field: writing `* 3 * * *` instead of `0 3 * * *` makes a job run sixty times during the 3 o'clock hour, and the run list shows consecutive minutes right away. The second is mixing the day fields, covered above.

Then scan the ten timestamps. Gaps that are longer or shorter than you expected usually point at a misplaced step or a range that stops one value early.

## Running it

crony needs Python 3.8 or newer with Tk. On Debian and Ubuntu, add it with `sudo apt install python3-tk`.

```
python3 app.py
```

Or download `crony.pyz` from the Releases page:

```
python3 crony.pyz
```

## Keys and mouse

- Ctrl+S saves the expression in the box to your list.
- Double-click a saved item to load it.
- Select a saved item and press Delete to remove it.

The text box has focus on start, so you can begin typing straight away.

## How the next runs are found

Nothing is shelled out and no cron library is used. The program walks forward day by day from the current minute, checks whether the day fits the month, day-of-month and weekday rules, and then walks the allowed hours and minutes inside that day in order. Collecting ten results is nearly instant for ordinary schedules. A schedule that can never fire, such as `0 0 31 2 *`, is abandoned after about nine years of searching and shows an empty list.

## Expressions worth trying

| Expression | Reads as |
| --- | --- |
| `0 9 * * mon` | 09:00 every Monday |
| `*/5 * * * *` | every five minutes |
| `30 2 1 * *` | 02:30 on the first of each month |
| `0 0,12 * * *` | midnight and noon, every day |
| `15 10 * jan,jul *` | 10:15 every day in January and July |
| `0 22 * * 1-5` | 22:00 on weekdays |

Wording for the more unusual shapes follows one pattern: first the time, then the day of the month, then the weekdays, then the months. A schedule with several minutes and hours is spelled out as a list, such as "At minute 0 and 30, past hour 9 and 17", rather than squeezed into a single clock time.

## Short answers

**Why does `5/20` mean 5, 25 and 45?** A step that follows a single number starts there and continues to the top of the field, which is how most cron implementations treat it.

**Why is Sunday allowed as both 0 and 7?** Vixie cron accepts either, and many crontabs in the wild use 7. Both are folded to the same day.

**Are names case sensitive?** No. `MON`, `Mon` and `mon` are the same.

**Does an empty box crash it?** The error line reports that five fields are required, and the list stays empty until the expression is complete.

## Saved expressions

They are stored as a JSON list in `~/.config/crony/saved.json`, or in `%APPDATA%\crony\saved.json` on Windows. Whitespace is tidied before saving, and invalid expressions are never saved.

## What it does not do

- No seconds field and no year field, so Quartz-style six or seven field expressions are rejected.
- No `L`, `W`, `#` or `?` extensions, which only some schedulers understand.
- Times are shown in the local timezone of this computer. A server in another zone will differ.
- Daylight-saving gaps and overlaps are ignored, so a job at 02:30 on a clock-change night is listed as if the time existed.
- It explains the schedule only. It does not read your crontab or run anything.

## Roadmap

- Show the schedule in another timezone.
- Read a crontab file and explain each line.
- Highlight which field is wrong inside the box.
- Optional support for a leading seconds field.

## License

MIT.
