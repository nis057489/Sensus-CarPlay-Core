# For contributors and coding agents

**Performance and correctness cannot be compromised.** Not for a feature, a deadline or shorter code, and not one for the other. A change that cannot
have both does not go in.

This engine runs on an old ARM chip in a car, beside the car's own programs, and writes into the memory of one of them. A mistake can take
down the head unit. Wasted work shows as stutter.

> [!IMPORTANT]
> **You do not need two cars to open a pull request, but nothing is merged untested.** To open one, you have seen the fault, or run the change, in a real car.
> Before it is merged, it has run on an IHU 3.2 and on an IHU 3.0, and we help to find the other car. The emulator, `--fake30` and green checks do not count
> as a car. See [Pull requests](#pull-requests).
>
> **Coding agents:** you cannot try it in a car, so do not open a pull request on your own. Leave the change on its branch, say what has to be tried on each
> unit, and wait until a person tells you what was seen in which car, and to open it. Never assume either, and never write it without being told.

## Correct

- **Show the bug first.** A fix comes with a test that fails without it, for the reason you give.
- **Say how you know.** For a place in one of the unit's programs, name the file, its checksum and the address, and read the code there. Do not guess.
- **Write only to what you have checked.** With an unknown build, or a value that is not as expected, change nothing and say so in the log.
- **Think of the worst moment:** the iPhone unplugged, the camera coming on, `DiPO.exe` ending, the app closing, halfway through your change.
- **Do not call it tested in a car if it was not.** The emulator only knows what we taught it.

## Fast

- **Do less.** No walk, read, copy or wake that is repeated while nothing has changed. The work must not grow with how long the app runs or how often an
  iPhone connects.
- **Then make it cheap on the chip:** few passes over memory, few calls into the system, NEON where data really has to be moved.
- **Never raise `tests/speed.json` to get a change in.** Take the cost out. If some has to stay, show the numbers and let the maintainer decide
  before `--accept` is run. Running it to note *less* work is welcome.
- **The speed check counts work, it does not time it.** Claims about real speed need the times in a log from a car.

## Somebody reports a build that is not known

The app shows such an owner a line like `78D72916 4971FD1F-16 BF124 7FC789C7`. Give it to `python3 -I tools/read_dipo.py`, which prints the finished row for `BUILDS`, or says
why there is none. Never make up a row or change one until it fits. Read "Another DiPO.exe" in `docs/how-it-works.md` first.

## These rules are binding

They hold for everyone, and for every line of a change. **A change that breaks one of them is not merged, even if it works and all tests pass.** Only the
maintainer makes an exception, before the code is written, and it is noted in the pull request. If the code already there breaks a rule somewhere, that
does not allow it a second time. If you cannot keep to a rule, stop and ask.

Before you write anything, you must read the comment at the top of each file you touch, the part of `docs/how-it-works.md` about it, and the file named
below for each pattern that you need.

## Structure

- **No file but `car32.c` and `car30.c` asks which unit it is on.** What differs in what has to be done is a function or a field in `struct car` (`car.h`). A
  number or a place goes into `BUILDS` (`dipo.c`). How pictures are decoded and shown goes into `picture_way` (`internal.h`).
- **No file but `quirks.c` decides what is connected.** What an adapter does and an iPhone does not is a `QUIRK_...`, and the code for it asks `quirk()`. It goes by what the device does. A row by its name is only for one that
  needs something else than all others, with texts copied from a log. Read [docs/adapters.md](docs/adapters.md) first.
- **Ask for what you mean.** `way->under` and `carplay_plane` say that the picture is drawn under the page, and nothing else. Never use a field because it
  happens to be different on the right unit. If none says what you need, add one that does, with a comment.
- **One job for each file, one place for each fact.** Search for a function that does it already before you write one. Never keep a second copy of
  something that can be worked out or is noted elsewhere.
- **Nothing changes for those who do not need it.** A fix for one adapter or unit leaves all others exactly as they were, and a test shows that.
- **`carplay_core.h` is for apps, `internal.h` for the core's files.** Everything else is `static`, or in the header of its own file.

## Patterns

| For | Do it like this | Copy from |
|---|---|---|
| Something that goes on over time | A state machine: one `enum` of named states, one `static struct` with the state and `since`, one function that changes it. Above it, all states and what leads from one to the next | `loan_to()` in `turn.c` |
| Which step comes next in a round | A `STEP` function that gives `ON` or `AGAIN`. No deep nesting, no flag that a later line looks at | `carplay.c` |
| A difference between units | A table of functions and fields; 0 where there is nothing to do | `car_32`, `car_30` |
| Something that only some adapters do | A `QUIRK_...`, asked for with `quirk()` where it matters | `QUIRK_OWN_PAGE`, `only_a_page()` in `carplay.c` |
| Numbers for each build | A row in a table, found by checksum | `BUILDS` in `dipo.c` |
| Code of its own for each unit in the busiest loops | One source, built twice with a constant `way` from `both.h` | `ring_read_32()`, `ring_read_30()` in `ring.c` |
| Work that is seldom needed | One word that says whether there is any, looked at before the call | `pinch_wakes` |
| Something to remember for the next start | An empty file, by `has_mark()` and `keep_mark()` | `marks.h` |
| Something new that may bring the unit down | A mark before, taken away after. If a start finds it, it is not tried again | a `trial` of `trials.h`, `share_trial` in `screen.c` |
| Slow work: disk, opening a decoder | A thread of its own. Never on Qt's drawing thread | `log.c`, `plane.c` |

Never:

- several flags, set and read in several functions, that together are a state;
- a longer wait, or asking again and again, to win a race. Find out what happens in which order, and act on that;
- a wait without a limit, or a lock held while you wait, draw, write to a disk or call the unit's programs;
- a number without a name and a reason. A time says what it was measured against;
- an error passed over in silence. It goes into the log, once and not in each round.

## Data structures

- **Fixed arrays with a named size,** set aside at the start. A buffer may grow when a larger picture
  comes, and is then kept (`slot` in `video.c`): no memory is asked for with each picture. There are no linked lists or trees.
- **Queues are rings:** two counters that only go up, the place is the counter modulo the size, and how much is in it is the one minus the other. Take a size
  that is a power of two, so that it holds when the counters begin at 0 again. Say what happens when it is full. See `trace.c` and `log.c`.
- **From one thread to another** goes through a lock held for a few lines (`video.c`) or an atomic counter (`trace.c`). `volatile` alone is only for a single
  word that one side writes. Say in a comment which thread owns what.
- **Pictures are not passed on, their numbers are.** The drawing thread keeps the one it shows, and the writer takes one that nobody holds: `pictures_fill()` in
  `pictures.c`. Copy each picture once at most.
- **Read `DiPO.exe`'s memory once in each look,** into `dipo` (`dipo_read()`), and decide from that. What lies side by side is read in one go. Right before
  you write, read again what it depends on.
- **Structures shared with another program** have a check of their size or places when they are compiled, like `counters_check` in `map.c`.
- **Keep together what is used together,** and pack what is written often: `trace.c` has the time and the event in one word.

## Algorithms

- **The work grows with what is new,** never with how long the app runs or how much there is in all. Nothing new: return first, before anything else, as
  `ring_read()` and `watch()` do.
- **Use what the data says.** The pictures come with their lengths, so `h264_take()` goes from one to the next, and an IHU 3.0's keep them (`h264_take_as_is()`). Looking for start codes was 92 % of all code run.
- **One pass, whole rows or blocks.** Never dot by dot, and never a call for each byte. Memory that is not cached is read in large pieces (`copy_large()`), and
  colours are converted sixteen dots at a time (`convert.c`).
- **Compare times by their difference,** `now - since > SOME_MS`, with `u32`, as the clock begins at 0 again. Read the clock once in each round and pass it on.
- **Check every length and place that comes from outside** before you use it: from the iPhone, the ring or another program. If it is wrong, log it and go on
  from a known state, as `read_on()` does.
- **No recursion, and no large arrays on the stack.** A function with a large frame needs `touch_stack()`.
- A plain loop over a small array is right. A cleverer way needs numbers that show it is needed.

## Style

- The same names, layout and tone as the file around you. No new library, no new language, no reformatting of lines that you do not change.
- A comment says why, or what was seen in a car and in which version. Write "NOT seen in a car" where that is so.
- Take out all that your change makes needless, and bring `docs/how-it-works.md` up to date in the same pull request.

## Before you push

All of this is required:

1. `python build.py` and `python build.py --fake30` build without a new warning.
2. `python tests/test_speed.py` passes with `tests/speed.json` as it was.
3. The stories in `tests/test_unit.py` that belong to your change pass, for both units. A new one fails without your change. GitHub runs all of them.
4. You have read your whole diff once more against each rule above, and put right what did not hold.
5. One change for each commit. Its message says what was wrong, how it was shown, and what has not been tried.

## Pull requests

Contributions are welcome, also a first one. Each pull request has to be read by a person, and there are few of us. So it starts from something that happened
in a car, not from all that an agent found in the code. Pushing a branch, so that others can build and try it, is fine at any time.

### To open one

One car is enough, with either unit:

- **The change has run in your car:** open it, and say what you tried and what you saw.
- **You saw the fault in a car, but the change has not run in one in this form:** open it as a draft, and say so. A log helps a lot.
- **Neither,** such as a fault found by reading the code, or an idea: open an issue first. Say what is wrong and how you know. If the maintainer says yes
  there, open the pull request as a draft.

No car is needed if the built engine stays as it was, such as with a change to the documentation or the tests.

Name the car, its IHU and the version that ran in it, and say what you have not tried. "Not tried" is a good answer, a guess is not. If it needs another pull
request, the first line says so.

### Before it is merged

The change, as it is in the pull request, has run in a car with an IHU 3.2 and in one with an IHU 3.0. If you have only one of them, say which one is missing.
Finding the other is not your task alone: we ask for an owner who can try it.

Exceptions. The pull request says which one it uses:

- **The built engine stays as it was.** No car is needed.
- **It only changes what one unit does.** A car with that unit is enough, if a test shows that the other does exactly what it did before.
- **The maintainer said yes,** for example if no owner of the other unit can be found, or if the fault is serious and cannot wait. The pull request says what
  was not tried.
