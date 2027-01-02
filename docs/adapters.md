# Adapters and their quirks

An adapter for CarPlay without a cable stands in the iPhone's place, and does some things that no iPhone does. Each of these is a **quirk**. [core/quirks.c](../core/quirks.c) is the only place
that knows which device has which. The code that deals with a quirk asks `quirk(QUIRK_...)`, and never for a maker or a model. It is made like the tables of USB drivers in Linux, such as `qmi_wwan.c`.

| Quirk | What the device does | Where it is dealt with | Seen |
|---|---|---|---|
| `QUIRK_UNASKED` | takes the screen without being asked | [adapter.c](../core/adapter.c) | IHU 3.2 |
| `QUIRK_LETS_GO` | gives the screen back, and takes it again by itself | [adapter.c](../core/adapter.c); `phone_took_it()` in [car30.c](../core/car30.c) | both |
| `QUIRK_OWN_PAGE` | shows a page of its own first, in whole pictures only | `only_a_page()` in [carplay.c](../core/carplay.c) | IHU 3.0, an Ottocast U2-Air Pro |

## How a device gets its quirks

1. **By what it does.** This holds for every device that is not known, and is how all adapters are dealt with today. `quirk_ways` in [car32.c](../core/car32.c) and [car30.c](../core/car30.c) has
   the quirks that adapters on that kind of unit were seen to have. Each is dealt with only once the device does it. So nobody has to report an adapter for it to work, and the quirk that was seen with
   one Ottocast helps every other adapter that does the same. On an IHU 3.2, those that are `proven` hold only once an adapter has been in the car (`data\adapter`), and not for a device that has waited
   to be asked, as an iPhone does.
2. **By its name.** A row in `KNOWN` ([quirks.c](../core/quirks.c)) adds quirks for one device, takes some away, or changes how long it is waited for. **There is no row yet**, as no log has shown so far
   what an adapter says of itself.

## What a device says of itself

As it connects, a device says its model, build and version. They are in the log:

```
[device] model "...", build "...", version "...": not one with quirks of its own
```

- **Only on an IHU 3.2, and only while the map on the driver display is turned on.** The places were read in the `DipoClient.dll` of a 3.2, and are compared by a checksum (`NAMES_32` in [into.c](../core/into.c)). We have not had the file of
  a 3.0, so nothing is read there, and only what the device does counts.
- **An adapter may pass on what its iPhone says.** Whether any says something of its own has NOT been seen in a car yet. A model like `iPhone14,5` proves nothing, and there must be no row for one.
- The device's name and its address are never read. They are somebody's own, and logs are posted.

An app gets the same as `carplay_device`, with "adapter" or "iPhone" in front where what the device did has told that, and can show it to the owner. The example's window gives it to the page as `device`, and
`carplay_sum` as `sum`. CarPlay Full shows both under **Report an adapter** in its settings.

## You have an adapter that does not work well

1. Turn on the map on the driver display if your car has an IHU 3.2, even if the adapter does not show it. Connect through the adapter, and do what goes wrong.
2. Right after that, plug in a USB stick with a folder that has the name the app gives to `core_start()`: `CarPlay-logs` for CarPlay Full and the example.
3. Do the same once with the cable, if you can. The difference shows what is the adapter's.
4. Open an issue with the logs, the adapter's maker and model, its firmware, the car and its IHU. Copy the `[device]` line if there is one. If there is none, the logs are still what is needed.

## You want to add a quirk

Take the first of these that is enough:

1. **The device does something that has a quirk already,** on a unit whose `quirk_ways` lacks it: add it there, with a log from a car.
2. **It does something new.** Add a `QUIRK_...` to [quirks.h](../core/quirks.h), with what was seen. Deal with it where it matters, behind `quirk()`, and only at the moment when the device does it. Put it into the
   `quirk_ways` of the unit it was seen on.
3. **What is right for other adapters is wrong for this one.** Only then it gets a row in `KNOWN`:

   ```c
   /* issue 99, a 2020 XC60 with an IHU 3.2: it never takes the screen again */
   { "Maker Model", { "its model", "its build" }, .lacks = QUIRK_LETS_GO },
   ```

   The texts are copied from the `[device]` line of a log. One that is left out fits everything, one that ends with `*` fits all that begin so. The first row that fits counts, so a single build goes above its
   whole model. Never make up a text, and never use one that fits an iPhone: `test_quirks.py` refuses that.

For each of them:

- a story in `tests/test_unit.py` with the times from the log, which fails without the change, and one that shows that a device without the quirk is dealt with as before;
- `python tests/test_quirks.py` for the rules of the table;
- this page's table, if the quirk is new.
