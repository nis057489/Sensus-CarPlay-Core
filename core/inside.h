/* inside.h - what inside.c, which runs in the unit's DiPO.exe, and into.c, map.c and pinch.c, which run in the app, have in common */
#pragma once
#include "quirks.h"

enum { INSIDE_MAGIC = 0x50414D3D, INSIDE_ROOM = 512 << 10, INSIDE_RING = 1 << 20, INSIDE_SETTINGS = 512 };      /* the magic is raised with every change of this file or of inside.c */
enum { HOOK_INFO, HOOK_SESSION, HOOK_SETUP, HOOK_REPORT, HOOK_OVER, HOOK_TELL, HOOK_ANSWER, HOOK_READER, HOOKS };      /* the last one: where our thread begins. An IHU 3.0 starts a thread as ARM code, whatever the address says */
enum { DO_THREAD, DO_WAIT, DO_CLOSE, DO_ACCEPT, DO_RECV, DO_CLOSESOCKET, DO_IOCTL, DO_SELECT, DO_TICKS, DO_SLEEP, DO_READ, DO_ERROR, DOES };
enum { END_NONE, END_CLOSED, END_ERROR, END_OURS, END_PIECE, END_PICTURE };      /* how the map's connection ended: the iPhone closed it; the network's error; we did, as the next one was asked for, as a piece was not as it can be, or as a picture could not be opened */
/* Two fingers. A report has for each its number, whether it is down, and x and y from 0 to 32767, the lower byte first. The unit's own has one finger, without a number */
enum { ONE_BYTES = 5, FINGER_BYTES = 6, TWO_BYTES = 2 * FINGER_BYTES, SCREEN_BYTES = 119, OWN_MOST = 72 };
enum { MISSED_NOTHING, MISSED_SESSION, MISSED_CALLER, MISSED_OTHER, MISSED_SCREEN, MISSED_TIE };      /* no session was seen; another caller; another session's; the library has no touch screen; that belongs to no or another session */
enum { TOLD_NOTHING, TOLD_OWN, TOLD_ONE, TOLD_TWO };   /* what the iPhone that is connected has heard: nothing yet; of one finger, as no more was wanted; of one, though two were; of two */

/* Where things are, which differs between the units: in DipoClient.dll, counted from where that is loaded, and in its objects (into.c has the numbers) */
typedef struct {
  u32 client;                                          /* -> the library's client, which leads to its server */
  u32 copy, made, event;                           /* its own functions, to which the pointers led: copyProperty, sessionCreated, deviceEvent */
  u32 asked, asks, stack, from;                        /* the word that it asks copyProperty for near the end of /info, and from where; how many words of the function between lie on the stack, and at which word behind them is where that goes back to */
  u32 conn, answers, back;                             /* whose /info it is. conn 0: the session is in the r8 that was kept. Else conn is the word with the connection, which has the session at +8, in what the function that answers has kept of its caller, and `back` the word that says where in the library that caller is: answers */
  u32 hid, screen, own, own_bytes;                     /* the words hidDevices and hidDescriptor; the description of its touch screen */
  u32 data_new, data_at, data_bytes, dict_get, dict_set, dict_typed, dict_type, list_type, list_typed, list_count, release;
  u32 touch, report, context;                          /* in the client: its touch screen; in that: who gets its reports, and for which session */
  u32 settings;                                        /* in the client: -> +0x60: how wide and how high the picture is */
  /* the rest is for the map only. k_...: the library's words, as it keeps them */
  u32 k_displays, k_type, k_uuid, k_fps, k_wide, k_high, k_width, k_height, k_features, k_streams, k_id, k_port, k_force_key, k_params, k_url;
  u32 dict_new, dict_keys, dict_values, dict_number, dict_set_number, number_new, list_new, list_values, list_add, text_new;      /* dict_set_number 0: a number is made with number_new, and put in like anything else */
  u32 add_stream, listen, key_old, key_new, aes_begin, aes_run, aes_end, chacha_begin, chacha_also, chacha_run, chacha_end, send_command;      /* key_new, chacha_: 0: the library has only the older kind of key */
  u32 text_type, text_copy, k_named[NAMED];            /* what a phone says of itself as it connects, see quirks.h. text_copy(text, to, bytes, kind): 0: it does not fit. 0: these places are not known of this library */
  u32 setup, setup_from, setup_stack, setup_back, setup_caller, request;      /* its function that is called before a SETUP is answered; from where; how many words lie on the stack then, the word behind them that says where its caller goes back to, and what that is; which of the kept words is the request */
  u32 s_setup, s_family, s_key, s_paired;              /* in a session: the pointer to that function; the network's kind; its keys */
  /* async 0: a command may be sent from any thread. Else only from the library's queue for requests, as it shuts its line for events there without looking: requests -> +4 is that queue, async puts
   * a function into it, let_go gives it back. s_over: a session's pointer to `over`, called when it ends; s_events: 0: it has no such line */
  u32 async, requests, let_go, over, s_over, s_events;
} lib_places;

typedef struct {
  /* written by Lysview before anything runs */
  u32 magic, bytes;                                    /* bytes: of all, the buffers too */
  u32 lib;                                             /* where DipoClient.dll is */
  lib_places at;
  u32 input;                                           /* DiPO.exe's car_places.input: -> +8: the touch thread, +0xC: where the picture is */
  u8 screen[SCREEN_BYTES + 1];                         /* the description with two fingers */
  u32 thunk[HOOKS][4];                                 /* ARM: ldr ip, [pc]; ldr pc, [pc]; this structure; the function */
  u32 does[DOES];                                      /* functions of coredll.dll and ws2.dll, which are at the same place in every program */
  u32 reader;                                          /* where inside_reader is there: a function's address in the code itself would be Lysview's */
  u32 width, height, wide_mm, high_mm, fps;
  u32 safe[4];                                         /* x, y, width, height of what can be seen between the gauges */
  u8 *room, *ring;
  char key_url[12], key_features[20], alt[12], id[40];
  char areas[12], key_first[16], key_x[16], key_y[16], key_safe[12], show[8], extended[20], zoom[20], key_zoom[16];
  /* written by Lysview at any time */
  volatile u32 on, key_wanted;                         /* on: the map; not before it has room and ring */
  volatile u32 pinch;                                  /* from the next connection on */
  volatile u32 placed;                                 /* 1: where the picture is is known, and is whole. Without it there is no second finger */
  volatile u32 area[2], size[2], scale[2];             /* the picture's corner on the screen, how large it is for touches, and 32767 / size, times 65536 */
  char url[96];
  volatile int zoom_to;                                /* steps closer, or below 0 further away, from where the iPhone begins */
  /* written inside */
  volatile u32 infos, sessions, setups, asked, came, ended, bad, port, error, sealed;
  volatile u32 end_how, end_what, end_part, end_at;    /* of the last connection of the map that ended, written before `ended` counts it: END_...; the error, or the piece's bytes; how much of a piece had come, or its kind; GetTickCount */
  volatile u32 closing;                                /* we are closing it ourselves */
  volatile u32 missed;                                 /* MISSED_...: what was not as expected as this iPhone asked what the car has */
  volatile u32 fingers;                                /* TOLD_... */
  device_name named;                                   /* what this one has said, whole before `setups` counts it */
  u32 client_session, second, last[2];                 /* second: the number of the second finger, 0: none; last: where it was */
  u8 report[TWO_BYTES];
  u32 session, thread, listener, conn;
  volatile int zoomed;                                 /* steps that this stream's iPhone was told */
  u32 zoom_next, step_wanted;                          /* not before that time, 0: there is no picture yet; one step is to be said */
  volatile u32 posted, busy, show_wanted;              /* for `async`: something of ours waits in the queue; it is at work with the session; the iPhone is to be told once more what the map looks like */
  u32 queue;                                           /* kept for as long as our thread may need it */
  u32 aes[16], chacha[72];                             /* the library's: 0x2C and 0xEC bytes */
  u8 key[32], iv[16], nonce[8], head[128];
  volatile u32 settings_bytes;
  u8 settings[INSIDE_SETTINGS];                        /* the stream's last ones, for a Lysview that starts later */
  volatile u32 put;                                    /* counts all bytes ever put into the ring: { bytes, kind }, then the data, filled up to 4 */
  volatile u32 start;                                  /* what it was when this stream came */
} inside;

#ifdef __cplusplus
extern "C" {
#endif
void inside_begin(void), inside_end(void);
void inside_info(void), inside_session(void), inside_setup(void), inside_report(void), inside_over(void), inside_tell(void), inside_answer(void);
u32 inside_reader(inside *p);
#ifdef __cplusplus
}
#endif
