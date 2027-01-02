/* tests/quirks_test.c - core/quirks.c on the PC: which quirks hold for what is connected. Built and run by test_quirks.py. The devices here are made up: they are for the rules only, and no car has any of them. */
#include "../core/quirks.c"
#include <stdio.h>
#include <stdarg.h>

const car_places *dipo_at;
static int fails, kept;
static void check(const char *what, int ok) { printf("%s %s\n", ok ? "ok    " : "FAILED", what); if (!ok) fails++; }
void log_line(int level, const char *f, ...) { (void)level; (void)f; }
int has_mark(const wchar_t *name) { (void)name; return kept; }
int fmt(char *t, int n, const char *f, ...) { va_list a; va_start(a, f); int k = vsnprintf(t, (size_t)n, f, a); va_end(a); return k < n ? k : n - 1; }
void keep_mark(const wchar_t *name, int on) { (void)name; kept = on; }

static const known_device MADE_UP[] = {
  { "one build of it", { "Test1,1", "B7" }, .lacks = QUIRK_LETS_GO },
  { "all others of it", { "Test1,1" }, .has = QUIRK_OWN_PAGE, .again_ms = 9000 },
  { "a family", { "Fam*", 0, "3.*" } },
  { 0 }
};
static const char *as(const char *model, const char *build, const char *version)
{
  device_name n = { { 0 } };
  strncpy(n[0], model, NAMED_BYTES - 1); strncpy(n[1], build, NAMED_BYTES - 1); strncpy(n[2], version, NAMED_BYTES - 1);
  known = known_as(MADE_UP, n);
  return known ? known->name : "";
}

int main(void)
{
  static const quirk_ways WAITS = { .has = QUIRK_UNASKED | QUIRK_LETS_GO, .proven = QUIRK_UNASKED | QUIRK_LETS_GO, .again_ms = 5000 }, AT_ONCE = { .has = QUIRK_LETS_GO | QUIRK_OWN_PAGE, .again_ms = 3000 };
  static car unit; static car_places place; place.kind = &unit; dipo_at = &place;

  unit.quirks = WAITS; quirks_remembered();
  check("no adapter has been in this car: nothing is done for one", !quirk(QUIRK_UNASKED) && !quirk(QUIRK_LETS_GO) && !quirks_met());
  quirks_shown(DEVICE_ADAPTER, "the test"); check("one shows itself: that is kept, and its quirks hold", kept && quirks_met() && quirk(QUIRK_UNASKED) && quirk(QUIRK_LETS_GO));
  check("not those that were never seen on this kind of unit", !quirk(QUIRK_OWN_PAGE));
  quirks_gone(); check("the next one is not known, and may be one", quirks_device == DEVICE_UNKNOWN && quirk(QUIRK_UNASKED));
  quirks_shown(DEVICE_IPHONE, 0); check("it waits to be asked: none of it for an iPhone", !quirk(QUIRK_UNASKED) && !quirk(QUIRK_LETS_GO));
  quirks_gone(); quirks_shown(DEVICE_ADAPTER, "the test"); check("so long it is waited for", quirk_again_ms() == 5000);
  unit.quirks = AT_ONCE; kept = 0; quirks_remembered(); quirks_gone(); check("a unit where nothing has to be proven: at once", quirk(QUIRK_LETS_GO) && quirk(QUIRK_OWN_PAGE) && quirk_again_ms() == 3000);
  quirks_shown(DEVICE_IPHONE, 0); check("and for an iPhone too, as it only holds once it does so", quirk(QUIRK_LETS_GO));

  quirks_gone(); check("the first row that fits counts", !strcmp(as("Test1,1", "B7", "1"), "one build of it") && !quirk(QUIRK_LETS_GO) && quirk(QUIRK_OWN_PAGE));
  unit.quirks = WAITS;
  check("another build of it has its own row", !strcmp(as("Test1,1", "B8", "1"), "all others of it") && quirk(QUIRK_OWN_PAGE) && quirk_again_ms() == 9000);
  check("known by its name, it need not have shown itself in this car before", quirks_met() && quirk(QUIRK_UNASKED));
  check("a star stands for any end, in each text", !strcmp(as("Family9", "", "3.1"), "a family") && !*as("Family9", "", "4.1") && !*as("Fa", "", "3.1"));
  check("a part of a text does not fit", !*as("Test1,11", "B7", "1") && !*as("Test1,", "B7", "1"));
  check("one that says nothing is not known, and all is as ever", !*as("", "", "") && !quirks_met() && !quirk(QUIRK_UNASKED) && quirk_again_ms() == 5000);

  unit.quirks = WAITS; kept = 0; quirks_remembered(); quirks_gone();
  quirks_shown(DEVICE_ADAPTER, "the test"); check("what the page shows: what it is by what it does", !strcmp(carplay_device, "adapter"));
  const char *before = carplay_device; device_name n = { "Test1,1", "B7", "1" }; quirks_named(n); n[0][0] = 'X';
  check("and what it says of itself, in another text", !strcmp(carplay_device, "adapter, model \"Test1,1\", build \"B7\", version \"1\"") && carplay_device != before);
  quirks_named(0); quirks_gone(); check("it stays when it is unplugged", !strncmp(carplay_device, "adapter, model", 14));
  quirks_shown(DEVICE_IPHONE, 0); check("the next one has nothing of it", !strcmp(carplay_device, "iPhone"));

  for (const known_device *k = KNOWN; k->name; k++) check(k->name, k->is[NAMED_MODEL] && k->is[NAMED_MODEL][0] != '*' && strncmp(k->is[NAMED_MODEL], "iPhone", 6));      /* a row must not fit everybody */
  return fails != 0;
}
