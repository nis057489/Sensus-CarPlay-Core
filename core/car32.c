/* car32.c - how DiPO.exe of an IHU 3.2 is dealt with, where it is more than a place or a number (those are in BUILDS, dipo.c), and how its pictures are shown: video.c and screen.c */
#include "adapter.h"
#include "both.h"
#include "size.h"
#include "turn.h"

static struct { u32 at, first, newest; } listed;       /* where the library keeps its list, the first one in it, and the newest at that time. 0: not known yet, or DiPO.exe is another one */
/* DipoClient.dll makes a screen for each connection, adds it to a list (its 0x572B4) and never takes one out. What it tells an iPhone is always the first one's
 * (0x576B4), while the client leads to the newest. So from the second connection on, what is written to the client's reaches nobody. Read in the DipoClient.dll
 * that belongs to 4971FD1F; the one of 0F5D5C05 is the same file.
 * As none is ever taken out, the first one stays the first: the list is only gone through when a new connection has brought a new screen. */
static u32 told_32(u32 client)
{
  enum { UI = 0x730E8, SCREENS = 0xA24FC, ARRAY = 0x156, COUNT = 0x1C / 4, ITEMS = 0x20 / 4 };      /* UI: see map.c. An array: its kind, ..., how many, where they are */
  u32 newest = client ? dipo_word(client + dipo_at->told) : 0, array[ITEMS + 1], size[4];
  if (listed.first && (!newest || newest == listed.newest)) return listed.first;
  if (!listed.at) {
    u32 ui = dipo_at->ui ? dipo_word(dipo_at->ui) : 0;
    if (ui <= UI || (ui - UI) & 0xFFF) return newest;
    listed.at = ui - UI + SCREENS;
  }
  u32 list = dipo_word(listed.at);
  if (!list || !dipo_peek(list, array, sizeof array) || (array[0] & 0xFFFF) != ARRAY || !array[COUNT]) return newest;
  u32 first = dipo_word(array[ITEMS]);
  if (!first || !dipo_peek(first + 0x18, size, sizeof size) || size_known(size, 4) < 0) return newest;      /* nothing is written to what does not look like a screen of ours */
  listed.newest = newest; listed.first = first;
  return first;
}
static int told_forget(int all)
{
  int had = listed.first != 0;
  listed.first = 0;
  if (all) listed.at = 0;
  return had;
}

static int allow_32(u32 no_after, int back) { (void)no_after; (void)back; return adapter_has_it() ? TAKE_HAS : TAKE_DONE; }

static int taken_32(u32 in)
{
  if (in == SAID_CARPLAY) dipo_poke_word(dipo_at->status, turn_said);
  /* The camera or a call may have come in between. Its word may be the one that was just written over, but who has the screen was noted before that. */
  dipo.status = dipo_word(dipo_at->status); dipo.owner = dipo_word(dipo.screen + SCREEN_OWNER);
  if (turn_is_lent()) {
    if (dipo.status == turn_said || dipo.status == SAID_CARPLAY) dipo.status = dipo.owner == 2 ? SAID_CAMERA : SAID_OFF;
    LOG("[car] the car took the screen at the same moment");
    dipo_poke(dipo_at->ask, &turn_no, 1);                          /* if DiPO.exe comes to our word only now, the phone must not be asked */
    turn_lend();
    if (in != SAID_CARPLAY && menu_ours_is_last(SAID_CARPLAY)) turn_ours_comes();     /* the car's word came before ours. The other way round, its word is the last one in the queue */
    return TAKE_DONE;
  }
  return in == SAID_CARPLAY ? TAKE_DONE : TAKE_FAILED;
}

const picture_way video_way = VIDEO_WAY;
/* Seen in a car, with one adapter: a new stream had begun within 1.2 s each time. An adapter is given more */
#define QUIRKS_32 { .has = QUIRK_UNASKED | QUIRK_LETS_GO, .proven = QUIRK_UNASKED | QUIRK_LETS_GO, .again_ms = 5000 }
const car car_32 = { .name = "IHU 3.2", .run = carplay_run_32, .way = &video_way, .words = 1, .guides = 1, .unasked = 1, .quirks = QUIRKS_32, .player_stays = 1, .told = told_32, .told_forget = told_forget, .allow = allow_32, .taken = taken_32 };
