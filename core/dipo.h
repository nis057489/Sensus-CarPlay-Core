/* dipo.h - the unit's DiPO.exe: finding it, knowing which build it is, its memory, and what is noted there at the moment. Nothing here decides anything. */
#pragma once
#include "internal.h"

typedef struct car car;
typedef struct {
  u32 sum;                                             /* of the code */
  u32 status;                                          /* what the menu last said is on the screen, see SAID_ */
  u32 client;                                          /* -> +settings -> the settings, +0x60: width, height, both in mm, features, pictures a second.
                                                        * -> +told -> what each iPhone is told, +0x10: pictures a second, ?, width, height, both in mm */
  u32 session;                                         /* 3, 4: an iPhone is connected with CarPlay */
  u32 ask_kind;                                        /* what to open on the phone; 0: what was open last */
  u32 screen;                                          /* -> +0x1C: whose the screen is, see OWNER_ */
  u32 input;                                           /* -> +8: the touch thread; +0xC: x, y, w, h of the picture; +0x38: touches are wanted */
  u32 ask, ask_not, stream;                            /* bytes: ask the phone for its screen; but do not; a picture stream runs */
  u32 ui;                                              /* where it has the address of DipoClient.dll's dipo_command_request_ui, for map.c. 0: not known, then a 3.2 has no map for the driver display */
  u32 settings, told;                                  /* see client */
  u32 other;                                           /* how the menu says that something else is on the screen, see SAID_OTHER */
  u32 phone;                                           /* the screen is the phone's from this owner on */
  u32 fps;                                             /* what the iPhone is asked for, if its way does not say it: picture_way.fps */
  const car *kind;                                     /* what is done differently: car.h */
} car_places;
extern const car_places *dipo_at;                      /* the row of the build that runs, once dipo_find() has given LINK_READY */

enum { SAID_CAMERA, SAID_CALL, SAID_MEDIA, SAID_CARPLAY, SAID_OFF, SAID_POPUP };      /* a 3.0 knows only 0 to 4, and 4 is SAID_OTHER there */
#define SAID_OTHER (dipo_at->other)
enum { OWNER_CAR = 0, OWNER_LENT, OWNER_PHONE = 3 };   /* from OWNER_LENT up to car_places.phone: lent to the car (1 and 2; a 3.0 has 2 for the phone too); 4: the phone's for a while */

/* places in what the rows of BUILDS lead to, the same in all builds so far. In `screen`: who has it. In `told`: the size that the next iPhone is told, and how many pictures a second. In
 * `input`: its thread; x, y, width, height of the picture; whether touches are passed on; see NOT_YET in turn.c. In that thread: the same four; the finger that is passed on, and behind it the list of touches */
enum { SCREEN_OWNER = 0x1C, TOLD_RATE = 0x10, TOLD_SIZE = 0x18, INPUT_THREAD = 8, INPUT_PLACE = 0xC, INPUT_ON = 0x38, INPUT_WORD = 0x40, THREAD_PLACE = 0xF0, THREAD_FINGERS = 0x100 };

/* What was noted there at the last dipo_read(). Who acts on it right after a write reads it anew himself */
extern struct dipo_state { u32 client, settings, told, screen, input, session, status, owner, stream; } dipo;
int dipo_read(void);                                   /* 0: DiPO.exe is not there any more. All but who has the screen: turn_who_has() */

u32 dipo_programs(void);                               /* looks which programs run, tells the log who has come and gone, and gives DiPO.exe's number; 0: it is not there */
enum { UNDER_EARLY = 1, UNDER_THERE };                 /* may_under: the page is made for a picture that lies under it, and is still to come, or is there. 0: it is not, or has not said so */
int dipo_open(u32 id, int may_under);                  /* LINK_READY, or why not: LINK_... */
extern int dipo_rival;                                 /* Lysview runs: it writes the same places, and does not know of dipo_alone() */
int dipo_alone(void);                                  /* 0: another app on this core runs */

/* dipo_peek(), dipo_poke() and dipo_process() are in internal.h, for map.c and the like */
u32 dipo_word(u32 at);
int dipo_poke_word(u32 at, u32 v);
int dipo_checksum(u32 at, u32 bytes, u32 *sum);
enum { CODE = 0x1E000, CODE_BYTES = 0x1A000 };         /* the functions that were read */
enum { PLACES = 9 };                                   /* of car_places, from status to stream: looked for in its code */
#define SUM_BEGIN 0x811C9DC5u                          /* FNV-1a over 32-bit words */
static inline u32 sum_add(u32 sum, u32 word) { return (sum ^ word) * 0x01000193u; }
u32 dipo_number(void);
