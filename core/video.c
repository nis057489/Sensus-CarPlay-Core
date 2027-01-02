/* video.c - the unit's own H.264 decoder (Renesas OpenMAX IL, libomxr_core.dll), used the way the unit's DecoderFilterH264.dll
 * uses it, and the pictures it makes. From SensusAuto, whose decoder this is.
 *
 *   carplay.c -> queue -> [decoder thread] -> OMX -> [picture thread]: copy -> one of four pictures -> the drawing thread
 *
 * The map for the driver display (map_video.c) goes another way: the decoder thread decodes it on the processor (map_soft.c), so that the unit's
 * decoder is the middle screen's alone. If that cannot be, or is not wanted (dim_chip), it goes the way above too,
 * but not where there is no such library: picture_way.map_chip.
 *
 * omx.h has the numbers and structures. */
#include "h264.h"
#include "omx.h"
#include "pictures.h"

enum { STATE_MS = 2000, CLOSED_MS = 3000, INPUT_MS = 1000, CHECK_MS = 50, COPY_MS = 500 };      /* limits for a decoder that hangs, chosen and not measured: none is waited out in good order */
enum { LOOK_MS = 250, SOON_MS = 5 };                   /* how often a thread looks without having been woken; SOON: a picture waits only for its time */
enum { LATER_TRIES = 100, LATER_MS = 5 };              /* the decoder says that it takes no more just now: for half a second, then the picture is lost */
enum { MOST_BAD = 3, MOST_BROKEN = 20 };               /* pictures in a row that it does not take, and errors since the last one that came out, until it is started anew */
enum { ROUND = 32, LARGE = 200000, KEPT_MORE = 65536, FULLS = 64, TOO_OLD_MS = 5000 };      /* rows and columns are whole ROUNDs; LARGE: a picture of more bytes is noted; FULLS: a power of two, more than it has buffers; TOO_OLD: that is no delay, but a clock that is of no use */

/* ---- what is asked for ---- */
static struct { int w, h, x, y, cw, ch; } want, now;       /* now: what the open decoder was opened for */
static volatile int asked, wanted;                     /* asked: counts video_start and video_stop; wanted: 1 after a start */
static lock lk;
static HANDLE work, room, state_event, filled_event, shut_event;
static volatile int shut_for;                          /* up to which of `asked` the decoder has been closed */
volatile unsigned video_pictures;
void (*volatile video_came)(void);
volatile int video_failed;

/* ---- the queue from carplay.c ---- */
#ifndef SECOND
enum { SLOTS = VIDEO_SLOTS };
#else
enum { SLOTS = MAP_SLOTS };
#endif
static struct { u8 *p; u32 n, cap, ts, types; } slot[SLOTS];
static u32 slot_in, slot_out, slots_full;
static int in_use = -1;                                /* the decoder is reading this one, also if a video_start has emptied the queue meanwhile */

/* ---- the pictures: pictures.c. With the lock ---- */
enum { MOST = MOST_LENT };
static pictures pics = PICTURES_NONE;
static int picture_mode;                               /* the decoder runs, and may be given buffers */

/* Only one thread starts, stops and pushes: carplay.c's. So a picture is copied without the lock, which the drawing thread wants too: the decoder does not look at the place before slot_in has moved on. */
void video_push(const u8 *p, u32 n, u32 ts, u32 types)
{
  lock_in(&lk);
  int full = slot_in - slot_out >= SLOTS || !wanted;
  if (slot_in == slot_out && in_use < 0) slot_in = slot_out = 0;      /* nothing waits: the same few are used again. In turn, each of them would keep the largest picture it ever had. Found by dkholode (Mjolnir 0.1.32) */
  u32 i = slot_in % SLOTS;
  lock_out(&lk);
  if (full) {
    if (slots_full++ < 5) LOGE("[video] a picture is lost: %s", wanted ? "the decoder does not keep up" : "nothing is started");
    return;
  }
  if (slot[i].cap < n) {
    u32 cap = (n + KEPT_MORE) & ~(u32)(KEPT_MORE - 1);
    if (slot[i].p) ihu_free(slot[i].p);
    slot[i].p = ihu_alloc(cap);
    slot[i].cap = slot[i].p ? cap : 0;
  }
  if (slot[i].cap < n) { LOGE("[video] no memory for a picture of %u bytes", n); return; }
  copy_fast(slot[i].p, p, n);
  slot[i].n = n; slot[i].ts = ts; slot[i].types = types;
  lock_in(&lk); slot_in++; lock_out(&lk);
  SetEvent(work);
}

int video_room(void) { return SLOTS - (int)(slot_in - slot_out); }
int video_waits(void) { return (int)(slot_in - slot_out); }

/* ---- the decoder ---- */
static struct {
  HANDLE dll; int (*init)(void), (*deinit)(void), (*get)(omx **, const char *, void *, void *), (*release)(omx *), (*log_mode)(u32);
} lib;
#ifndef SECOND
int omx_open;                                          /* decoders of both copies of this file: OMX_Deinit ends it for all of them */
#else
extern int omx_open;
#endif
static omx *dec;
static volatile u32 at_state;
static volatile int in_hand;                           /* taker() is at work on one of the decoder's buffers, without the lock */
static volatile int broken;                            /* errors since the last picture */
#define PORT_WORDS 24
static u32 port[2][PORT_WORDS];
static u32 first_port;
static omx_buffer *in_all[MOST], *out_all[MOST];
static omx_buffer *in_free[MOST], *out_full[FULLS];
static volatile u32 in_put, in_got, out_put, out_got;
static u32 fed, fed_bytes, ready_told;

static int on_omx_event(omx *h, void *app, u32 event, u32 a, u32 b, void *p)
{
  (void)h; (void)app; (void)p;
  if (event == 0) { LOGD("[video] done: command %u, %u", a, b); if (a == CMD_STATE) { at_state = b; SetEvent(state_event); } }
  else if (event == 1) { LOGE("[video] the decoder reports error %x (%u)", a, b); if (a != 0x80001005u) broken++; }
  else if (event == 3) LOG("[video] the decoder has new settings for port %u (%x)", a, b);
  else LOGD("[video] decoder event %u: %x %x", event, a, b);
  return 0;
}
static int on_emptied(omx *h, void *app, omx_buffer *b) { (void)h; (void)app; lock_in(&lk); in_free[in_put++ % MOST] = b; lock_out(&lk); SetEvent(room); return 0; }
static int on_filled(omx *h, void *app, omx_buffer *b) { (void)h; (void)app; lock_in(&lk); out_full[out_put++ % 64] = b; lock_out(&lk); SetEvent(filled_event); return 0; }
static void *const callbacks[3] = { (void *)on_omx_event, (void *)on_emptied, (void *)on_filled };

static int go_to(u32 state, const char *name)
{
  ResetEvent(state_event);
  int e = dec->command(dec, CMD_STATE, state, 0);
  LOGD("[video] to state %s: %x", name, e);
  return e;
}
static int reached(u32 state, const char *name)
{
  for (u32 t = GetTickCount(); GetTickCount() - t < STATE_MS; ) { if (at_state == state) return 1; WaitForSingleObject(state_event, CHECK_MS); }
  LOGE("[video] the decoder does not reach the state %s", name);
  return 0;
}

#ifdef SECOND
#include "map_soft.h"
volatile int dim_chip, map_lost;
unsigned map_ms;                                       /* all the time the processor took so far */
#endif

static void show_port(const char *when, const u32 *p)
{
  LOG("[video] port %u, %s: %u buffers (at least %u) of %u bytes, %ux%u, row %d, rows %u, coding %x, colour %x", p[2], when, p[4], p[5], p[6], p[12], p[13], (int)p[14], p[15], p[19], p[20]);
}

#ifdef SECOND
static void soft_keep(void);
#endif
static int shut(void)
{
#ifdef SECOND
  soft_end();
#endif
  if (!dec) return 0;
#ifndef SECOND
  lock_in(&lk);                                        /* its buffers go: first nobody may look at them any more */
  pictures_gone(&pics);
  lock_out(&lk);
  screen_buffers_gone();
#endif
  LOG("[video] closing the decoder, %u pictures were given to it, %u kB", fed, fed_bytes >> 10);
  if (at_state == STATE_RUN && !go_to(STATE_IDLE, "idle")) reached(STATE_IDLE, "idle");
  if (at_state == STATE_IDLE) go_to(STATE_LOADED, "loaded");
  lock_in(&lk); picture_mode = 0; lock_out(&lk);       /* from here on taker() takes no other one in hand */
  for (int i = 0; in_hand && i < COPY_MS; i++) Sleep(1);
  if (in_hand) LOGE("[video] a picture is still being copied after half a second");
  for (int i = 0; i < MOST; i++) {
    if (in_all[i]) dec->release(dec, first_port, in_all[i]);
    if (out_all[i]) dec->release(dec, first_port + 1, out_all[i]);
    in_all[i] = out_all[i] = 0;
  }
  reached(STATE_LOADED, "loaded");
  int e = lib.release(dec), f = __sync_sub_and_fetch(&omx_open, 1) == 0 && lib.deinit ? lib.deinit() : 0;
  LOGD("[video] released: %x %x", e, f);
  dec = 0;
  return 0;
}

#ifndef SECOND
int video_more, video_sorted;
static int unsorted;                                   /* this decoder was told not to sort */
enum { SCREEN_KEEPS = 3 };
static int more;                                       /* this decoder was asked for more buffers */
static int set_port(u32 *p)
{
  u32 had = p[4];
  more = 0;
  if (p[2] != first_port && video_more) {              /* the screen keeps three: the newest, the one on show, and that before it. The decoder is to have as many as ever */
    p[4] = p[5] + SCREEN_KEEPS;
    if (!dec->set(dec, P_PORT, p)) { more = 1; return 0; }
    LOG("[video] no more than %u buffers can be had", had);
    p[4] = had;
  }
  return dec->set(dec, P_PORT, p);
}
static void can_lend(int x, int y)
{
  const u32 *p = port[1];
  int good = more && p[4] >= p[5] + SCREEN_KEEPS && p[14] == SHARE_ROW && p[15] && !x && !y;
  for (u32 i = 0; i < p[4] && good; i++) good = !((u32)out_all[i]->data & 15) && out_all[i]->room >= p[14] * p[15] * 3 / 2;
  if (more && !good) LOG("[video] the buffers cannot be used by the graphics themselves");
  lock_in(&lk);
  pictures_lent(&pics, good ? (int)p[4] : 0, (int)p[15]);
  for (int i = 0; i < pics.lent; i++) pics.all[OWN + i].at = out_all[i]->data;
  lock_out(&lk);
}
int video_buffers(u8 **data, int *rows, u32 *number)
{
  int n = 0;
  if (!work) return 0;
  lock_in(&lk);
  n = pics.lent;
  if (n) { *rows = pics.lent_rows; *number = pics.lent_number; }
  for (int i = 0; i < n; i++) data[i] = pics.all[OWN + i].at;
  lock_out(&lk);
  return n;
}
void video_lend(int how, u32 number)
{
  if (!work) return;
  lock_in(&lk); pictures_lend(&pics, how, number); lock_out(&lk);
}
int video_held(void) { int no = pics.who[TRIED]; return no < 0 ? -1 : no - OWN; }
#else
static int set_port(u32 *p) { return dec->set(dec, P_PORT, p); }
#endif

#define TRY(what, call) do { int e_ = (call); LOGD("[video] " what ": %x", e_); if (e_) { LOGE("[video] " what " failed: %x", e_); return 0; } } while (0)

static int open_decoder(int w, int h)
{
  u32 init[4] = { 16, 0 }, unit[4] = { 16, 0 };
  if (!lib.dll) {
    if (!(lib.dll = dll_load("libomxr_core.dll"))) return 0;
    lib.init = dll_function(lib.dll, "OMX_Init"); lib.deinit = dll_function(lib.dll, "OMX_Deinit");
    lib.get = dll_function(lib.dll, "OMX_GetHandle"); lib.release = dll_function(lib.dll, "OMX_FreeHandle"); lib.log_mode = dll_function(lib.dll, "OMXR_SetLogMode");
    if (!lib.init || !lib.get || !lib.release) { lib.dll = 0; return 0; }
  }
  if (lib.log_mode) lib.log_mode(0);
  broken = 0; at_state = STATE_LOADED;
  in_put = in_got = out_put = out_got = 0; fed = fed_bytes = ready_told = 0;
  TRY("OMX_Init", lib.init());
  TRY("OMX_GetHandle", lib.get(&dec, "OMX.RENESAS.VIDEO.DECODER.H264", 0, (void *)callbacks));
  if (!dec) return 0;
  __sync_add_and_fetch(&omx_open, 1);
  TRY("video ports", dec->get(dec, P_VIDEO_INIT, init));
  first_port = init[3];
  LOGD("[video] %u ports from %u", init[2], init[3]);
  for (u32 i = 0; i < 2; i++) {
    u32 *p = port[i];
    memset(p, 0, sizeof port[i]);
    p[0] = 0x60; p[2] = first_port + i;
    TRY("port settings", dec->get(dec, P_PORT, p));
    show_port("as it was", p);
    p[12] = (u32)w; p[13] = (u32)h;
    if (i) { p[14] = (u32)((w + ROUND - 1) & ~(ROUND - 1)); p[15] = (u32)((h + ROUND - 1) & ~(ROUND - 1)); p[20] = NV12; }
    TRY("port settings wanted", set_port(p));
  }
  u32 f[7] = { 0x1C, 0, first_port + 1, 0, 0, NV12, 0 };
  int e = dec->set(dec, P_FORMAT, f);
  LOGD("[video] output colour NV12: %x", e);
  unit[2] = first_port;
  e = dec->get(dec, P_STORE_UNIT, unit);
  if (!e) { unit[3] = 0; e = dec->set(dec, P_STORE_UNIT, unit); }
  LOGD("[video] whole pictures at a time: %x", e);
#ifndef SECOND
  /* It sorts the pictures, for streams whose order to be shown is another one than that in which they come. For that it keeps each until the next has
   * come: a whole picture later, or a second, if the phone sends none (runs 29 to 34 in a car). The iPhone's come in the right order. */
  unsorted = 0;
  if (!video_sorted) {
    u32 order[4] = { 0x10, 0, first_port + 1, 0 }, was = 9;
    e = dec->get(dec, P_REORDER, order);
    if (!e) { was = order[3]; order[3] = 0; e = dec->set(dec, P_REORDER, order); }
    unsorted = !e;
    LOG("[video] pictures come out as they are decoded: %x, it was %u", e, was);
  }
#endif
  for (u32 i = 0; i < 2; i++) { port[i][0] = 0x60; port[i][2] = first_port + i; TRY("port settings read back", dec->get(dec, P_PORT, port[i])); show_port("now", port[i]); }
  if (port[0][4] > MOST || port[1][4] > MOST || !port[0][4] || !port[1][4]) { LOGE("[video] a number of buffers that cannot be"); return 0; }

  if (go_to(STATE_IDLE, "idle")) return 0;
  for (u32 k = 0; k < 2; k++) for (u32 i = 0; i < port[k][4]; i++) {
    omx_buffer *b = 0;
    int r = dec->allocate(dec, &b, first_port + k, 0, port[k][6]);
    if (r || !b) { LOGE("[video] buffer %u of port %u: %x", i, first_port + k, r); return 0; }
    if (!i) LOGD("[video] buffers of port %u: header size %x version %x, %u bytes at %x", first_port + k, b->size, b->version, b->room, (u32)b->data);
    if (k && b->size >= 0x50 && b->size < 0x100) {     /* does it say where the picture is for other chips? */
      const u32 *q = (const u32 *)(const void *)b;
      LOGD("[video] output buffer %u: %x %x %x %x, %x %x %x %x, %x %x %x %x, %x %x %x %x, %x %x %x %x", i, q[0], q[1], q[2], q[3], q[4], q[5], q[6], q[7], q[8], q[9], q[10], q[11], q[12], q[13], q[14], q[15], q[16], q[17], q[18], q[19]);
    }
    (k ? out_all : in_all)[i] = b;
    if (!k) { lock_in(&lk); in_free[in_put++ % MOST] = b; lock_out(&lk); }
  }
  if (!reached(STATE_IDLE, "idle")) return 0;
  if (go_to(STATE_RUN, "running") || !reached(STATE_RUN, "running")) return 0;
  lock_in(&lk); picture_mode = 1; lock_out(&lk);
  for (u32 i = 0; i < port[1][4]; i++) {
    int r = dec->fill(dec, out_all[i]);
    if (r) { LOGE("[video] giving output buffer %u: %x", i, r); return 0; }
  }
#ifndef SECOND
  can_lend(now.x, now.y);
#endif
  LOG("[video] the decoder runs");
  return 1;
}

static omx_buffer *free_input(void)
{
  for (u32 t = GetTickCount(); GetTickCount() - t < INPUT_MS; ) {
    omx_buffer *b = 0;
    lock_in(&lk); if (in_got != in_put) b = in_free[in_got++ % MOST]; lock_out(&lk);
    if (b) return b;
    WaitForSingleObject(room, CHECK_MS);
  }
  LOGE("[video] the decoder has not taken a picture for a second");
  return 0;
}

/* one picture, or the stream's settings and the picture after them: in pieces if it is larger than a buffer */
static int give(const u8 *a, u32 an, const u8 *b, u32 bn, u32 ts, u32 types)
{
  (void)types;
#ifdef SECOND
  if (soft_on()) {
    int good = soft_give(a, an, b, bn, ts, types);
    if (good) { fed++; fed_bytes += an + bn; soft_keep(); }      /* also what decoder() logs the first pictures by */
    else map_lost = 1;
    return good;
  }
#endif
  u32 at = 0, all = an + bn;
  u64 us = (u64)ts * 1000u;
  while (at < all) {
    omx_buffer *q = free_input();
    if (!q) return 0;
    u32 n = 0;
    while (n < q->room && at < all) {
      const u8 *from = at < an ? a + at : b + (at - an);
      u32 k = at < an ? an - at : all - at;
      if (k > q->room - n) k = q->room - n;
      copy_fast(q->data + n, from, k);
      n += k; at += k;
    }
    q->filled = n; q->offset = 0; q->ticks = 0;
    q->time_lo = (u32)us; q->time_hi = (u32)(us >> 32);
    q->flags = at == all ? FLAG_END_OF_FRAME : 0;
    int e;
    for (int i = 0; (e = dec->empty(dec, q)) == TRY_LATER && i < LATER_TRIES; i++) Sleep(LATER_MS);
    if (e) {
      LOGE("[video] the decoder does not take %u bytes: %x", n, e);
      lock_in(&lk); in_free[in_put++ % MOST] = q; lock_out(&lk);
      return 0;
    }
  }
  fed++; fed_bytes += all;
  return 1;
}

/* ---- the thread that feeds the decoder ---- */
static DWORD decoder(void *unused)
{
  static u8 config[1024];                              /* a stream's settings have a few dozen bytes */
  u32 config_n = 0, config_all = 0;
  int seen = 0, open = 0, bad = 0;
  (void)unused;
  touch_stack(16);
  for (;;) {
#ifdef SECOND
    WaitForSingleObject(work, soft_waits() ? SOON_MS : LOOK_MS);
    if (seen == asked) soft_keep();
#else
    WaitForSingleObject(work, LOOK_MS);
#endif
    if (seen != asked) {
      seen = asked;
      shut();
#ifdef SECOND
      soft_anew();
#endif
      config_n = config_all = 0; open = 0; bad = 0;
      lock_in(&lk);
      if (!wanted) { pictures_forget(&pics); slot_out = slot_in; }
      lock_out(&lk);
      shut_for = seen; SetEvent(shut_event);
    }
    while (wanted && seen == asked) {
      u32 i, have;
      lock_in(&lk); have = slot_in - slot_out; i = slot_out % SLOTS; if (have) in_use = (int)i; lock_out(&lk);
      if (!have) break;
      /* the slot is ours until slot_out moves on */
      if (!open) {
        lock_in(&lk); now = want; lock_out(&lk);
#ifdef SECOND
        if (!(dim_chip && carplay_map_chip()) && soft_begin()) { fed = fed_bytes = 0; open = 1; } else open = open_decoder(now.w, now.h) ? 1 : -1;
#else
        open = open_decoder(now.w, now.h) ? 1 : -1;
        if (open < 0 && (more || unsorted)) { LOGE("[video] not with more buffers and unsorted: once more, as ever"); shut(); video_more = 0; video_sorted = 1; open = open_decoder(now.w, now.h) ? 1 : -1; }
#endif
        if (open < 0) { LOGE("[video] there will be no picture"); video_failed = 1; shut(); }
      }
      if (!(slot[i].types & H264_PARTS)) {
        char h[200];
        LOG("[video] the stream's settings, %u bytes: %s", slot[i].n, hex_text(h, sizeof h, slot[i].p, slot[i].n, 48));
        if (slot[i].n <= sizeof config) { memcpy(config, slot[i].p, slot[i].n); config_n = config_all = slot[i].n; } else LOGE("[video] settings too large");
      } else if (open > 0) {
        if (fed < 3 || slot[i].n > LARGE) { char h[80]; LOGD("[video] picture %u, %u bytes, time %u: %s", fed, slot[i].n, slot[i].ts, hex_text(h, sizeof h, slot[i].p, slot[i].n, 16)); }
        if (give(config, config_n, slot[i].p, slot[i].n, slot[i].ts, slot[i].types)) { config_n = 0; bad = 0; } else bad++;
        if (bad > MOST_BAD || broken > MOST_BROKEN) {
          LOGE("[video] the decoder is started anew");
          shut(); open = 0; bad = 0; config_n = config_all;
        }
      }
      lock_in(&lk); in_use = -1; if (seen == asked) slot_out++; lock_out(&lk);
    }
  }
  return 0;
}

/* ---- the thread that takes the pictures ---- */

#ifndef SECOND
/* 64 bytes with each access. The decoder's memory is slow to read, in small pieces most of all. n: a multiple of 4 */
void copy_large(u8 *to, const u8 *from, u32 n)
{
  u32 left = n / 64;
  if (left) __asm__ volatile("1: vldmia %1!, {d0-d7}\n vstmia %0!, {d0-d7}\n subs %2, %2, #1\n bne 1b"
    : "+r"(to), "+r"(from), "+r"(left) : : "d0", "d1", "d2", "d3", "d4", "d5", "d6", "d7", "cc", "memory");
  if (n % 64) copy_fast(to, from, n % 64);
}
#endif

/* which of the two ways is the faster one on this unit: the first pictures are taken over in both in turn */
enum { TRIES = 60 };
static u32 tried, took[2];
static int way(void) { return tried < TRIES ? (int)(tried & 1) : took[1] < took[0]; }
static void way_took(u32 ms)
{
  if (tried >= TRIES) return;
  took[tried & 1] += ms;
  if (++tried == TRIES) LOG("[video] taking %u pictures over: %u ms the unit's way, %u ms in large pieces, which is used from now on: %s", TRIES / 2, took[0], took[1], took[1] < took[0] ? "large pieces" : "the unit's way");
}

/* how old the pictures are, counted from when they came from the phone */
static struct { u32 n, decoded, most; } age;
static struct { u32 n, drawn, most; } age_drawn;
static u32 skipped;
void video_drawn(void)
{
  enum { EACH = 200 };                                 /* so many pictures to a line in the log */
  u32 a;
  lock_in(&lk); a = pics.who[SCREEN] >= 0 ? GetTickCount() - pics.all[pics.who[SCREEN]].came : TOO_OLD_MS + 1; lock_out(&lk);
  if (a > TOO_OLD_MS) return;
  age_drawn.drawn += a; age_drawn.n++;
  if (a > age_drawn.most) age_drawn.most = a;
  if (age_drawn.n < EACH) return;
  LOG("[delay] a picture is decoded %u ms after it came (at most %u), and drawn after %u ms (at most %u); %u were left out for newer ones", age.n ? age.decoded / age.n : 0, age.most, age_drawn.drawn / age_drawn.n, age_drawn.most, skipped);
  memset(&age, 0, sizeof age); memset(&age_drawn, 0, sizeof age_drawn); skipped = 0;
}
u32 video_waited(void) { lock_in(&lk); u32 a = pics.who[SCREEN] >= 0 ? GetTickCount() - pics.all[pics.who[SCREEN]].ready : 0; lock_out(&lk); return a; }
static u32 came_at(const omx_buffer *b)               /* give() has put it there, and the decoder hands it on */
{
  u32 now = GetTickCount();
  u64 us = (u64)now * 1000u - ((u64)b->time_hi << 32 | b->time_lo);
  return us >> 32 ? 0 : now - (u32)us / 1000u;         /* a division of 64 bits is not to be had here */
}

#ifndef SECOND
void video_share(u8 *const *to, int row, int rows) { if (!work) return; lock_in(&lk); pictures_share(&pics, to, row, rows); lock_out(&lk); }
int video_writes(void) { return pics.who[FILLED] >= 0; }
#endif

static int fill(filling *f, int w, int h)              /* a place for a picture, and how it lies there; 0: no memory */
{
  lock_in(&lk);
  int shared = pics.row, good = pictures_fill(&pics, f, w, h), now_own = shared && !pics.row;
  lock_out(&lk);
  if (now_own) LOG("[video] %dx%d is too large for the memory shared with the graphics", w, h);
  if (!good) LOGE("[video] no memory for pictures");
  return good;
}
static int filled(const filling *f, int w, int h, u32 came)
{
  lock_in(&lk); int good = pictures_filled(&pics, f, w, h, came, GetTickCount()); lock_out(&lk);
  if (good) video_pictures++;
  return good;
}

#ifdef SECOND
static void soft_keep(void)                            /* no more of them than are drawn behind the wheel; the last one always */
{
  static u32 kept_at;
  u32 t = GetTickCount();
  if (!soft_waits() || t - kept_at < (u32)map_gap()) return;
  const soft_picture *p = soft_taken();
  int w = (p->w < now.cw ? p->w : now.cw) & ~1, h = (p->h < now.ch ? p->h : now.ch) & ~1;
  filling f;
  kept_at = t;
  if (!fill(&f, w, h)) return;
  u8 *o = f.y;
  for (int i = 0; i < h; i++, o += w) copy_fast(o, p->y + i * p->row, (u32)w);
  for (int i = 0; i < h / 2; i++, o += w) row_mixed(o, p->u + i * p->uv_row, p->v + i * p->uv_row, w / 2);
  filled(&f, w, h, soft_ts());
}
#endif

static void keep(const omx_buffer *b)
{
  const u32 *p = port[1];
  u32 row = p[14], rows = p[15] ? p[15] : p[13], w = (u32)now.cw, h = (u32)now.ch, t = GetTickCount();
  enum { SLOW_MS = 15, EACH = 300 };                   /* SLOW: nearly a picture's time at 60 a second; EACH: so many to a line in the log */
  static u32 slow, most, sum, count;
  filling f;
  if (!row) row = (u32)((now.w + ROUND - 1) & ~(ROUND - 1));
  if (b->room && row * rows + row * h / 2 > b->room) { LOGE("[video] a picture smaller than it should be: %u bytes, row %u, rows %u", b->room, row, rows); return; }
  if (!fill(&f, (int)w, (int)h)) return;
  const u8 *y = b->data + b->offset + row * (u32)now.y + (u32)now.x, *uv = b->data + b->offset + row * rows + row * (u32)(now.y / 2) + (u32)now.x;
  u8 *o = f.y, *colours = f.colours;
  const int to_row = f.row;
  int large = way() && !((w | row | (u32)to_row | (u32)y | (u32)uv | (u32)o) & 3);
  if (large) {
    for (u32 i = 0; i < h; i++, y += row, o += to_row) copy_large(o, y, w);
    for (u32 i = 0; i < h / 2; i++, uv += row, colours += to_row) copy_large(colours, uv, w);
  } else {
    for (u32 i = 0; i < h; i++, y += row, o += to_row) copy_fast(o, y, w);
    for (u32 i = 0; i < h / 2; i++, uv += row, colours += to_row) copy_fast(colours, uv, w);
  }
  if (to_row != (int)w) (void)*(volatile u32 *)(void *)(((u32)colours - (u32)to_row) & ~3u);      /* read back: all has arrived in the unit's memory */
  if (!filled(&f, (int)w, (int)h, came_at(b))) return;  /* the next one, then */
  if (video_came) video_came();
  t = GetTickCount() - t;
  way_took(t);
  if (t > most) most = t;
  sum += t;
  if (t > SLOW_MS) slow++;
  if (++count == EACH) { LOGD("[video] taking a picture over: %u ms on average, %u at most, %u of them over 15 ms", sum / EACH, most, slow); count = sum = most = slow = 0; }
}

static void refill(omx_buffer *b)
{
  b->filled = 0; b->offset = 0; b->flags = 0;
  int e = dec ? dec->fill(dec, b) : -1;
  if (e && picture_mode) LOGE("[video] giving an output buffer back: %x", e);
}
static int number_of(const omx_buffer *b) { for (int i = 0; i < MOST; i++) if (out_all[i] == b) return i; return -1; }
static int keeps(const omx_buffer *b, int how)         /* for the graphics, as it is */
{
  if (pics.lend != how || b->offset) return 0;
  int i = number_of(b);
  lock_in(&lk); int stays = pictures_keep(&pics, i, how, now.cw, now.ch, came_at(b), GetTickCount()); lock_out(&lk);
  return stays;
}
static int kept(const omx_buffer *b)                   /* a picture that is wanted. 1: the decoder does not get its buffer back yet */
{
  if (keeps(b, LEND_ALL)) { video_pictures++; if (video_came) video_came(); return 1; }
  keep(b);
  return keeps(b, LEND_ONE);
}

static DWORD taker(void *unused)
{
#ifdef SECOND
  u32 last = 0;
#endif
  (void)unused;
  touch_stack(8);
  for (;;) {
    WaitForSingleObject(filled_event, LOOK_MS);
    for (;;) {
      omx_buffer *b = 0;
      int run;
      lock_in(&lk); int i = pictures_back(&pics); if (i >= 0) b = out_all[i]; run = picture_mode; in_hand = b && run; lock_out(&lk);
      if (b) { if (run) refill(b); continue; }
      lock_in(&lk); run = picture_mode; if (out_got != out_put) b = out_full[out_got++ % 64]; in_hand = b && run; lock_out(&lk);
      if (!b) break;
      if (!run) continue;
      if (b->filled) {
        if (!ready_told) { ready_told = 1; LOG("[video] the first picture has come out: %u bytes, flags %x, brightness of its middle %u", b->filled, b->flags, b->data[b->offset + port[1][14] * (u32)(now.h / 2) + (u32)now.w / 2]); }
        broken = 0;                                    /* it copes */
        u32 a = GetTickCount() - came_at(b);
        if (a < TOO_OLD_MS) { age.decoded += a; age.n++; if (a > age.most) age.most = a; }
#ifdef SECOND                                          /* no more than are drawn. The wait comes first, so that the newest one is always taken, also when no other follows */
        u32 gap = (u32)map_gap(), gone = GetTickCount() - last;
        if (gone < gap) Sleep(gap - gone);
        last = GetTickCount();
#endif
        int newer;
        lock_in(&lk); newer = out_got != out_put; lock_out(&lk);
        if (newer) { skipped++; video_pictures++; } else if (kept(b)) continue;
      } else LOGD("[video] an empty buffer has come out, flags %x", b->flags);
      refill(b);
    }
  }
  return 0;
}

#ifdef SECOND
const u8 *video_look(const u8 **uv, int *w, int *h)
{
  const u8 *r = 0;
  if (!work) return 0;
  lock_in(&lk);
  r = pictures_look(&pics, uv, w, h);
  lock_out(&lk);
  return r;
}
#endif

const u8 *video_take(const u8 **uv, int *w, int *h, int *fresh, int *which)
{
  const u8 *r = 0;
  if (!work) return 0;
  lock_in(&lk);
  r = pictures_take(&pics, uv, w, h, fresh, which);
  lock_out(&lk);
  return r;
}

static void threads(void)
{
  enum { DECODES = 246, COPIES = 250, AFTER_ALL = 252 };
  if (work) return;
  lock_init(&lk);
  room = CreateEventW(0, 0, 0, 0); state_event = CreateEventW(0, 0, 0, 0); filled_event = CreateEventW(0, 0, 0, 0); shut_event = CreateEventW(0, 0, 0, 0); work = CreateEventW(0, 0, 0, 0);
  pics.news = filled_event;
#ifdef SECOND
  thread_start("map decoder", decoder, 0, 256 * 1024, AFTER_ALL);      /* after all that the middle screen needs, Qt's drawing (251) too */
  thread_start("map pictures", taker, 0, 128 * 1024, AFTER_ALL);
#else
  thread_start("decoder", decoder, 0, 256 * 1024, DECODES);
  thread_start("pictures", taker, 0, 128 * 1024, COPIES);   /* after carplay.c's thread (249): Lysview's author saw copying at 246, 60 times a second, keep that one from the ring until the stream was lost */
#endif
}

void video_start(int w, int h, int x, int y, int cw, int ch)
{
  threads();
  lock_in(&lk);
  want.w = w; want.h = h; want.x = x; want.y = y; want.cw = cw; want.ch = ch;
  slot_out = slot_in; slots_full = 0; video_failed = 0; wanted = 1; asked++;
  lock_out(&lk);
  SetEvent(work);
}

void video_stop(void)
{
  if (!work) return;
  lock_in(&lk); wanted = 0; asked++; lock_out(&lk);
  SetEvent(work);
}

void video_closed(void)                                /* after video_stop: comes back once the decoder is closed. The time is only for one that hangs */
{
  if (!work) return;
  u32 t = GetTickCount();
  while (shut_for != asked && GetTickCount() - t < CLOSED_MS) WaitForSingleObject(shut_event, CHECK_MS);
  if (shut_for != asked) LOGE("[video] the decoder does not close");
  else LOG("[video] closed, waited for %u ms", GetTickCount() - t);
}
