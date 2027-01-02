/* both.h - how the pictures of each kind of unit are decoded and shown, spelled out in a header, so that the compiler knows it: ring.c and carplay.c have their busiest
 * loops twice, one with each of these as a constant, and what the one unit does not need is left out of its own. With the tables in files of their own
 * both came out the same, to the byte.
 * Everybody else asks dipo_at->kind->way, which leads to one of the two (car32.c, plane.c). */
#pragma once
#include "car.h"

/* video.c and screen.c: an IHU 3.2. end_rounds: 5 s. More than menu_call() needs to take a call back: if the app is gone before, DiPO.exe waits for its second signal for ever.
 * round_ms: each picture wakes it, so this is for the menu alone */
#define VIDEO_WAY { \
  .block = 15, .first_ms = 3000, .end_rounds = 250, .round_ms = 5, .map_chip = 1, .map_show = display32_run, .read = ring_read_32, \
  .start = video_start, .push = video_push, .room = video_room, .stop = video_stop, .closed = video_closed, .waits = video_waits, .shown = screen_shown, \
}

/* plane.c and graph30.c: an IHU 3.0. map_fps: it has one decoder, which the middle screen needs, and a weak processor: 14 to 15 pictures of the map a second went well in a car
 * when 15 were asked for, and of 30 it drew 10 (Stormbreaker 0.1.8 and 0.1.12). end_rounds: 11 s, as joining the filters has ten itself */
#define PLANE_WAY { \
  .under = 1, .full_only = 1, .camera_waits = 1, .ends_player = 1, .stops_anew = 1, .shown_only = 1, .traced = 1, .timed = 1, .lengths = 1, \
  .first_ms = 8000, .again_ms = 100, .end_rounds = 550, .round_ms = 4, .map_fps = 15, .map_show = display30_run, .read = ring_read_30, \
  .start = plane_start, .push = plane_push, .room = graph30_room, .stop = plane_stop, .closed = plane_closed, .waits = graph30_waiting, .shown = plane_shown, \
  .found = plane_found, .fps = plane_fps, .round = plane_round, .anew = graph30_anew, .place = graph30_place, .opening = plane_joining, \
  .covered = graph30_covered, .wants_key = graph30_wants_key, .alone = graph30_alone, \
}
void plane_start(int width, int height, int crop_x, int crop_y, int crop_w, int crop_h);
void plane_push(const u8 *p, u32 n, u32 ts, u32 types);
void plane_stop(void), plane_closed(void), plane_found(void), plane_round(int looked);
unsigned plane_shown(void);
u32 plane_fps(void);
int plane_joining(void);
#include "graph30.h"
