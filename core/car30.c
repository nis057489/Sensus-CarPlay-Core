/* car30.c - how DiPO.exe of an IHU 3.0 differs from that of a 3.2, where it is more than a place or a number (those are in BUILDS, dipo.c).
 * What is told to iPhones, and that the car has to let go of the screen once, was found by kaamo5 (Lysview, https://github.com/kaamo5/lysviewv2.0). */
#include "turn.h"

enum { EACH_MS = 5 };                                  /* between two looks while something is waited for that comes within a few hundred ms */
enum { TERMS = 8 };                                    /* offset in what `screen` leads to: how the car has the screen now, see let_go() */
enum { TAKEN = 1, GIVEN_UP };                          /* the first word there: what the car did last. GIVEN_UP: at the word "CarPlay", if the screen was its own or lent */
enum { PHONE_SAYS = 0xC9134, IT_HAS = 1 };             /* what the phone last said of who has the screen */
enum { LIST = 0x1E8E8 };                               /* how far behind what LIBRARY_30 leads to the list in told_first() is */

/* A 3.0's DipoClient.dll makes a new object for each connection and adds it to a list, but tells every iPhone what is in the first one. The client
 * only has the newest, and none while no iPhone is there. The list: 0x56, 1, ...; +0x1C: how many; +0x20 -> they. */
static u32 told_first(u32 client)
{
  enum { KIND = 0x156, COUNT = 7, ITEMS = 8, WORDS };
  static int said_so;
  u32 list, head[WORDS], code = dipo_word(LIBRARY_30);
  if (code && dipo_peek(code + LIST, &list, 4)) {
    if (!list) return 0;
    if (dipo_peek(list, head, sizeof head) && (head[0] & 0xFFFF) == KIND) return head[COUNT] ? dipo_word(head[ITEMS]) : 0;
  }
  if (!said_so) { said_so = 1; LOGE("[car] the list of what iPhones are told cannot be read (%x, error %u): the size may be wrong after the iPhone was unplugged", code, GetLastError()); }
  return client ? dipo_word(client + dipo_at->told) : 0;
}

/* What the menu says right before we do is noted down first, and ours then wipes it out. If it was the camera, nobody would know any more that it is on:
 * so the menu's word is put back once ours has been taken in. Ours also took the screen from the camera. That is put back too: while the screen is noted as
 * lent, the phone's answer does not bring up the unit's own CarPlay page. */
static void menu_was_first(u32 ours, u32 menu)
{
  enum { LATE_MS = 1000 };
  if (menu_was_last()) return;                         /* it came after ours: nothing is wiped out */
  for (u32 t = GetTickCount(); GetTickCount() - t < LATE_MS; Sleep(EACH_MS)) {
    if (dipo_word(dipo_at->status) != ours) continue;
    LOG("[car] the menu's %u is put back", menu);
    if (menu <= SAID_CALL && dipo_word(dipo.screen + SCREEN_OWNER) == OWNER_CAR) dipo_poke_word(dipo.screen + SCREEN_OWNER, OWNER_LENT);
    dipo_poke_word(dipo_at->status, menu);
    return;
  }
}

/* A 3.0 tells each new iPhone that the car has the screen and that it may never take it. Only when the car takes the screen back from the unit's
 * own CarPlay does it say "you may, if the user wants it". Until then the phone answers our question with "the car has the screen". So the car is
 * made to take the screen back once before we ask. DiPO.exe says "never" again for each session, and an iPhone that connects once more (rejoin30.c) begins several
 * within some seconds. So it is looked at afterwards, and done again if need be. */
enum { LET_NOT, LET_ASK, LET_TAKEN };                  /* it failed, and the phone would refuse; it may be asked; it has taken the screen by itself */

/* From the moment in which the phone may take the screen, it can do so by itself, before it is asked. If the car is noted as the owner then, DiPO.exe has the menu switch to the car's
 * own CarPlay page, and that ends this app. It is the same after the phone has said no: that makes the car the owner, and a yes can be right behind it. Both were seen in a car by mazzarin (Mjolnir 0.1.26,
 * https://github.com/mazzarin/sensus-apps): 0.3 s after the permission, and 40 ms after the no. But DiPO.exe passes over all that the phone says of the screen while it is noted as lent to the car. So
 * that is noted until the phone has had its time. The camera or a call then finds it noted already, which is right for them; any other word of the menu's makes the car the owner, as ever.
 *
 * An iPhone on a wireless adapter first says yes and sends four whole pictures, which the decoder still holds. About a second later it gives the screen back, and 1.3 s after that it takes it by itself, for its
 * real pictures. Also seen in a car by mazzarin (Mjolnir 0.1.33), at each of three openings, and each time the car's own page came. So that no (`back`) is waited for longer. Those pictures may also be seen before that: only_a_page() in carplay.c.
 * 1: the phone has taken it. After this the screen is noted as the phone's, unless the menu has said something. */
static int phone_took_it(u32 no_after, int back)                 /* its answer to the permission must not come after our question either; nothing is known that tells when all has come */
{
  enum { ANSWER_MS = 500 };
  u32 owner = dipo.screen + SCREEN_OWNER, from = GetTickCount();
  int had = dipo_word(PHONE_SAYS) == IT_HAS, took = 0;
  int kept_off = dipo_word(owner) == OWNER_CAR && dipo_word(dipo_at->status) == turn_said && dipo_poke_word(owner, OWNER_LENT);
  u32 most = back && kept_off ? quirk_again_ms() : ANSWER_MS;
  if (no_after) LOG(back ? "[car] the iPhone gives the screen back, %u ms after it was asked, before anything of its own was seen: it may take it again by itself" : "[car] the iPhone says no, %u ms after it was asked: it is asked again", no_after);      /* only now, as each ms counts */
  while (!took && !carplay_ending && dipo_word(dipo_at->status) == turn_said && GetTickCount() - from < most) {
    if (kept_off && dipo_word(owner) != OWNER_LENT) break;  /* the iPhone is gone */
    if (back && (carplay_live == LIVE_ASKED || carplay_live == LIVE_NO)) carplay_live = carplay_wanted_full() ? LIVE_ASKED : LIVE_NO;      /* the page is told at once. It is waited for all the same, as the iPhone may still take the screen */
    Sleep(EACH_MS);
    took = !had && dipo_word(PHONE_SAYS) == IT_HAS;
  }
  if (!kept_off || dipo_word(owner) != OWNER_LENT || dipo_word(dipo_at->status) <= SAID_CALL) return took && dipo_word(owner) == OWNER_PHONE;      /* the menu has said something: it is right as it is */
  dipo_poke_word(owner, carplay_ending || dipo_word(dipo_at->status) != turn_said ? OWNER_CAR : OWNER_PHONE);
  if (dipo_word(dipo_at->status) <= SAID_CALL) { dipo_poke_word(owner, OWNER_LENT); return 0; }      /* just then */
  return took;
}
static int let_go(u32 no_after, int back)
{
  enum { NEVER = 1000, TIMES = 6 };
  u32 t[5];                                            /* what the car did last, how urgent, and who may do when: take, borrow, end a loan */
  if (dipo.owner != OWNER_CAR) return LET_ASK;
  int took = no_after ? phone_took_it(no_after, back) : 0;
  for (int n = 0;; n++) {
    if (carplay_ending || dipo_word(dipo_at->status) != turn_said) return LET_ASK;      /* allow() looks at that */
    if (took) { LOG("[car] the iPhone has taken the screen by itself"); return LET_TAKEN; }
    if (!dipo_peek(dipo.screen + TERMS, t, sizeof t)) return LET_NOT;
    LOG("[car] the car has the screen: %u, %u, taking %u, borrowing %u, ending %u", t[0], t[1], t[2], t[3], t[4]);
    if (t[0] == TAKEN && t[2] != NEVER) return LET_ASK;      /* after a refusal it is not TAKEN */
    if (n == TIMES) { LOG("[car] the phone still may not take it, after %d times: asked all the same", n); return LET_ASK; }
    if (!dipo_poke_word(dipo.screen + SCREEN_OWNER, OWNER_PHONE)) return LET_NOT;
    if (!turn_car_takes()) {                                /* all as it was, so that nothing happens when it is taken in late */
      if (dipo_word(dipo.screen + SCREEN_OWNER) == OWNER_PHONE) dipo_poke_word(dipo.screen + SCREEN_OWNER, OWNER_CAR);
      if (dipo_word(dipo_at->status) == SAID_CARPLAY) dipo_poke_word(dipo_at->status, turn_said);
      return LET_NOT;
    }
    took = phone_took_it(0, 0);
  }
}

/* DiPO.exe leaves the screen noted as lent if it had given it up before the camera came, as it does at the word "CarPlay". It notes who has the screen before it
 * notes the word, so another word than the camera's or a call's says that the loan is over. let_go() then has it noted there too. */
static void left_over(void)
{
  if (dipo.owner == OWNER_LENT && dipo.status > SAID_CALL && dipo.status != SAID_CARPLAY) dipo.owner = OWNER_CAR;
}

static int allow(u32 no_after, int back)
{
  if (dipo_word(dipo_at->status) != turn_said) return TAKE_AGAIN;  /* what carplay_look() saw is older. let_go() writes there, and the camera's word must not be lost */
  int may = let_go(no_after, back);
  if (back && may != LET_TAKEN && !carplay_ending && dipo_word(dipo_at->status) == turn_said && (!carplay_wanted_full() || dipo_word(dipo_at->session) < 3)) {
    LOG("[car] not wanted any more, or gone: the iPhone is not asked");
    if (dipo_word(dipo.screen + SCREEN_OWNER) == OWNER_PHONE) {
      dipo_poke_word(dipo.screen + SCREEN_OWNER, OWNER_CAR);
      if (dipo_word(dipo_at->status) <= SAID_CALL) dipo_poke_word(dipo.screen + SCREEN_OWNER, OWNER_LENT);      /* the camera, just then */
    }
    return TAKE_AGAIN;
  }
  if (carplay_ending || dipo_word(dipo_at->status) != turn_said) {
    if (may != LET_TAKEN && dipo.owner == OWNER_CAR && dipo_word(dipo.screen + SCREEN_OWNER) == OWNER_PHONE) dipo_poke_word(dipo.screen + SCREEN_OWNER, OWNER_CAR);      /* the menu's word is still to come, and is to find it as it was */
    return TAKE_AGAIN;
  }
  if (may != LET_NOT) dipo.owner = dipo_word(dipo.screen + SCREEN_OWNER);      /* phone_took_it() has noted it */
  return may == LET_TAKEN ? TAKE_HAS : may ? TAKE_DONE : TAKE_FAILED;
}

static int taken(u32 in)
{
  /* It was noted as the phone's, and our word leaves that. If it is not any more, the camera's came right before ours; or a call's, which is waited for in
   * the same way. The car has it too if the iPhone has just gone or has said no already, and then there may be no camera: nobody would say that it is over. */
  u32 has = dipo_word(dipo.screen + SCREEN_OWNER);
  if (in == SAID_CARPLAY && (has == OWNER_LENT || (has == OWNER_CAR && dipo_word(dipo_at->session) >= 3 && dipo_word(dipo.screen + TERMS) == GIVEN_UP))) in = SAID_CAMERA;
  if (in == NOT_TAKEN_IN) return TAKE_FAILED;
  if (in != SAID_CARPLAY) { menu_was_first(SAID_CARPLAY, in); turn_to(WAITING, "the menu was first"); return TAKE_AGAIN; }      /* the car has the screen */
  dipo_poke_word(dipo_at->status, turn_said);
  dipo.status = turn_said;
  return TAKE_DONE;
}

/* Seen in cars, with the adapters of mazzarin and of BlazingUFO (an Ottocast U2-Air Pro): it took the screen again 0.4 to 1.8 s after it had given it back */
#define QUIRKS_30 { .has = QUIRK_LETS_GO | QUIRK_OWN_PAGE, .again_ms = 3000 }
const car car_30 = { .name = "IHU 3.0", .run = carplay_run_30, .way = &plane_way, .maps = 1, .quirks = QUIRKS_30, .told_late = 1, .told = told_first, .allow = allow, .taken = taken, .left_over = left_over, .wiped = menu_was_first, .again = &rejoin_30 };
