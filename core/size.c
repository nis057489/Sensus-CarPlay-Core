/* size.c - the larger picture. The first iPhone after the unit's start is told the size in the settings, which is then noted down for all that follow. From
 * then on the settings only scale touches, so they have to be what the connected iPhone has. */
#include "car.h"
#include "size.h"

volatile int size_wish;
int size_between;
static const u32 unit_size[6] = { UNIT_W, UNIT_H, 134, 86, 8, 60 };
static u32 our_size[6] = { FULL_W, FULL_H, 134, 153, 8, 60 };      /* 748 pixels are 134 mm. The last one becomes car_places.fps */
void size_rate(u32 fps) { our_size[5] = fps; }
int size_known(const u32 *v, int n)
{
  if (!memcmp(v, our_size, 4u * (u32)(n < 5 ? n : 5)) && (n < 6 || v[5] == our_size[5] || (dipo_at->kind->way->fps && (v[5] == 30 || v[5] == 60)))) return 1;      /* another version, or this one before it changed its mind, may have asked for another number */
  return !memcmp(v, unit_size, 4u * (u32)n) ? 0 : -1;
}
int size_settings(int ours)
{
  const u32 *to = ours ? our_size : unit_size;
  LOG("[car] picture size in the settings: %ux%u", to[0], to[1]);
  log_sync();
  return dipo_poke(dipo.settings, to, sizeof our_size);
}

/* is.told looked for anew, and what is there is a size that we know. So before each write: a place that is only remembered may be somebody else's by now */
static int told_sure(void)
{
  u32 t[4];
  if (dipo_at->kind->told_forget) dipo_at->kind->told_forget(0);
  dipo.told = dipo_at->kind->told(dipo_word(dipo_at->client));
  return dipo.told && dipo_peek(dipo.told + TOLD_SIZE, t, sizeof t) && size_known(t, 4) >= 0;
}
static int tell(int ours)                          /* 0: it cannot be written; -1: nothing was, as it is not to be found */
{
  static int said_so;
  if (!told_sure()) { if (!said_so++) LOG("[car] what the next iPhone is told is not where it was: nothing is written"); return -1; }
  const u32 *to = ours ? our_size : unit_size;
  LOG("[car] the next iPhone is told %ux%u", to[0], to[1]);
  log_sync();
  return dipo_poke(dipo.told + TOLD_SIZE, to, 16) && dipo_poke_word(dipo.told + TOLD_RATE, to[5]);
}

static int told_ours(void) { u32 t[4]; return dipo.told && dipo_peek(dipo.told + TOLD_SIZE, t, sizeof t) && size_known(t, 4) == 1; }

static volatile u32 crashed;                           /* when. 0: it has not. Set by the thread that broke off, cleared by carplay.c's */
void size_crashed(void)                                /* on the thread that broke off. NOT seen in a car */
{
  if (carplay_link <= 0 || (carplay_size != 1 && carplay_size != 2) || !__sync_bool_compare_and_swap(&crashed, 0, GetTickCount() | 1)) return;
  size_put_back(carplay_size);
}

int size_keep(void)
{
  enum { GOES_ON_MS = 3000 };                          /* the unit ends a program that has crashed long before that. An assumption: it has not been measured */
  if (crashed) {                                       /* until it is clear whether there is an end, nothing is written over that */
    if ((int)(GetTickCount() - crashed) < GOES_ON_MS) return carplay_size;
    crashed = 0;
    if (!size_wish) size_wish = 1;
  }
  u32 v[6], t[4];
  int wish = size_wish, alone = dipo.session <= NO_PHONE || !dipo.told || size_between;      /* no iPhone, or none has been told a size yet, though the first may be connecting */
  if (!dipo.settings || !dipo_peek(dipo.settings, v, sizeof v)) return 0;
  if (dipo_at->kind->told_late && dipo.told && dipo_peek(dipo.told + TOLD_SIZE, t, sizeof t) && size_known(t, 4) < 0) {      /* nothing has been written there yet: it may be anything */
    static u32 unknown;
    if (unknown != dipo.told) { unknown = dipo.told; LOGE("[car] what iPhones are told is not a size we know, left alone: %x: %x %x %x %x", dipo.told, t[0], t[1], t[2], t[3]); }
    size_wish = 0;                                      /* no iPhone would get the size that is wished for */
    return size_known(v, 6) > 0 ? 3 : 0;
  }
  int has = size_known(v, 6), next = dipo.told && dipo_peek(dipo.told + TOLD_SIZE, t, sizeof t) ? size_known(t, 4) : has;      /* this iPhone, the next one */
  if (next < 0 && dipo_at->kind->told_forget && dipo_at->kind->told_forget(0) && told_sure() && dipo_peek(dipo.told + TOLD_SIZE, t, sizeof t)) next = size_known(t, 4);      /* the library has another list */
  if (has < 0 || next < 0) {
    if (!wish) return 0;
    LOGE("[car] not the size that was expected, left alone: %ux%u, %ux%u mm, %x, %u a second; next %d", v[0], v[1], v[2], v[3], v[4], v[5], next);
    return -1;
  }
  if (wish) {
    int done = dipo.told && (next != (wish > 0) || (wish > 0 && dipo_at->kind->way->fps && dipo_word(dipo.told + TOLD_RATE) != our_size[5])) ? tell(wish > 0) : 1;
    if (!done) return -1;
    if (done < 0) return carplay_size;                 /* at the next look */
    if (dipo.told || dipo.session <= NO_PHONE) size_wish = 0;      /* or the first iPhone is just connecting: once more when it is noted down */
    next = wish > 0;
  }
  int to = alone ? next : carplay_w != FULL_W ? has : carplay_h == FULL_H ? 1 : carplay_h == (int)unit_size[1] ? 0 : has;
  if ((to != has || (to && v[5] != our_size[5])) && !size_settings(to)) return -1;
  return to ? next ? 2 : 3 : next ? 1 : 0;
}

void size_put_back(int size)
{
  if (dipo_at->kind->told_late ? told_ours() : dipo.told != 0) tell(0);      /* the next one is told so even if none is there now */
  if (size && dipo.settings) size_settings(0);
  log_sync();
}
