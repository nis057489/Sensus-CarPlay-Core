/* quirks.c - see quirks.h */
#include "quirks.h"
#include "car.h"
#include "carplay_core.h"
#include "marks.h"

/* Devices that need something else than quirk_ways has for their kind of unit. A text that is 0 fits everything; one that ends with * fits all that begin so. The first row that fits counts.
 * There is none yet, as no log has shown so far what an adapter says of itself. Never make one up: each row names the log or the issue that it is from, and the car. */
typedef struct {
  const char *name;                                    /* for the log: maker and model, as on the box */
  const char *is[NAMED];                               /* model, build, version */
  u32 has, lacks;                                      /* QUIRK_..., beside those of quirk_ways, and not of those */
  u32 again_ms;                                        /* 0: as in quirk_ways */
} known_device;
static const known_device KNOWN[] = {
  { 0 }                                                /* the end */
};

static int fits(const char *want, const char *is)
{
  if (!want) return 1;
  while (*want && *want != '*' && *want == *is) { want++; is++; }
  return *want == '*' || *want == *is;
}
static const known_device *known_as(const known_device *k, const char (*is)[NAMED_BYTES])
{
  for (; k->name; k++) {
    int i = 0;
    while (i < NAMED && fits(k->is[i], is[i])) i++;
    if (i == NAMED) return k;
  }
  return 0;
}

int quirks_device;
static const known_device *known;                      /* what is connected, by its name; 0: not known */
static int met;                                        /* an adapter has been in this car: data\adapter. Before that, a car with a cable only is dealt with as ever */

static const char (*named)[NAMED_BYTES];                /* what it has said of itself; 0: nothing */
const char *volatile carplay_device = "";
static void told(void)                                 /* on carplay.c's thread. The page reads one text while the other is written */
{
  static char text[2][NAMED * NAMED_BYTES + 64];
  static int is;
  static const char *const DOES[] = { "", "iPhone", "adapter" };
  char *t = text[is ^= 1];
  if (named) fmt(t, sizeof text[0], "%s%smodel \"%s\", build \"%s\", version \"%s\"", DOES[quirks_device], quirks_device ? ", " : "", named[NAMED_MODEL], named[NAMED_BUILD], named[NAMED_VERSION]);
  else fmt(t, sizeof text[0], "%s", DOES[quirks_device]);
  carplay_device = t;
}

void quirks_remembered(void) { met = has_mark(L"adapter"); }
int quirks_met(void) { return met || known; }
void quirks_gone(void) { quirks_device = DEVICE_UNKNOWN; }
void quirks_shown(int device, const char *how)
{
  if (device == DEVICE_ADAPTER) {
    if (quirks_device != device) LOG("[device] this is no iPhone but an adapter: %s", how);
    if (!met) keep_mark(L"adapter", met = 1);
  }
  if (quirks_device == device) return;
  quirks_device = device;
  told();
}
void quirks_named(const char (*name)[NAMED_BYTES])
{
  static device_name kept;
  known = name ? known_as(KNOWN, name) : 0;
  named = 0;
  if (!name) return;
  memcpy(kept, name, sizeof kept); named = kept;
  told();
  LOG("[device] model \"%s\", build \"%s\", version \"%s\": %s", name[NAMED_MODEL], name[NAMED_BUILD], name[NAMED_VERSION], known ? known->name : "not one with quirks of its own");
}

int quirk(u32 which)
{
  const quirk_ways *way = &dipo_at->kind->quirks;
  u32 has = way->has;
  if (known) has = (has | known->has) & ~known->lacks;
  if (!quirks_met() || quirks_device == DEVICE_IPHONE) has &= ~way->proven;
  return (has & which) != 0;
}
u32 quirk_again_ms(void) { return known && known->again_ms ? known->again_ms : dipo_at->kind->quirks.again_ms; }
