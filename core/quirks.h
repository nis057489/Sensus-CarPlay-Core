/* quirks.h - what is connected in the iPhone's place, and what has to be done differently for it: the only place that decides that.
 *
 * It is made like the tables of USB drivers in Linux (qmi_wwan.c): a quirk has a name, the code that deals with it asks quirk(), and nothing but quirks.c knows which device has which. There are two ways to one:
 *   by what it does   For a device that is not known, the quirks of `quirk_ways` in car32.c and car30.c hold: all that adapters on that kind of unit were seen to do. Each is dealt with only once the device
 *                     does it, so this fits adapters that nobody has reported. It is where a new quirk begins
 *   by its name       A row in KNOWN (quirks.c), for a device that needs something else than that. Only with what its own log says of it
 * docs/adapters.md says how to add either. */
#pragma once
#include "util.h"

enum {
  QUIRK_UNASKED = 1,                                   /* it takes the screen without being asked: adapter.c, where that is news for DiPO.exe (`unasked` in car.h) */
  QUIRK_LETS_GO = 2,                                   /* it gives the screen back, and takes it again by itself: adapter.c, and phone_took_it() in car30.c */
  QUIRK_OWN_PAGE = 4,                                  /* it shows a page of its own first, in whole pictures only: only_a_page() in carplay.c */
};
typedef struct {
  u32 has;                                             /* QUIRK_..., of a device that is not known */
  u32 proven;                                          /* those of them that hold only once an adapter has been in this car, and not for one that has waited to be asked, as an iPhone does */
  u32 again_ms;                                        /* LETS_GO: so long it is waited for */
} quirk_ways;

/* What it says of itself as it connects (inside.c). An adapter may pass on what its iPhone says, so "iPhone14,5" does not prove that it is one. Its name and its address are never read: they are somebody's own, and logs are posted */
enum { NAMED_MODEL, NAMED_BUILD, NAMED_VERSION, NAMED, NAMED_BYTES = 48 };
typedef char device_name[NAMED][NAMED_BYTES];

enum { DEVICE_UNKNOWN, DEVICE_IPHONE, DEVICE_ADAPTER };      /* by what it does. UNKNOWN: it has done nothing yet that tells, or was there before this app */
extern int quirks_device;

void quirks_remembered(void);                          /* the app starts: whether an adapter has been in this car */
int quirks_met(void);                                  /* 1: one has, or what is connected is known by its name */
void quirks_shown(int device, const char *how);        /* it has done what only such a one does */
void quirks_gone(void);                                /* it is unplugged, or DiPO.exe has ended */
void quirks_named(const char (*name)[NAMED_BYTES]);    /* what it says of itself; 0: another one connects, or nothing is there any more */
int quirk(u32 which);                                  /* 1: what is connected has this one, or may have it */
u32 quirk_again_ms(void);
