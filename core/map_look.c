/* map_look.c - what the iPhone's map on the driver display looks like: what was chosen, kept in data\map-look, and the address that asks the iPhone for it.
 * map.c passes it on, inside.c says it to the iPhone.
 *
 * The iPhone draws all of it. The address's path says whether it is the map with the next turn, the map alone ("/map") or the next turn alone
 * ("/instructioncard"). The words come from LIVI (f-io), mib2q-carplay-rgi (luka-dev) and mhi2_altscreen_carplay (harman-f), as klusekP's
 * SensusCarPlay-Source puts them together; the code is our own. */
#include "internal.h"

volatile int dim_looks[MAP_LOOKS];

static int good(int what, int v)
{
  static const signed char LEAST[MAP_LOOKS] = { 0, 0, 0, -ZOOM_MOST, 0, 0 }, MOST[MAP_LOOKS] = { SHOWS - 1, CARDS - 1, 1, ZOOM_MOST, SIZES - 1, THEMES - 1 };
  return what >= 0 && what < MAP_LOOKS && v >= LEAST[what] && v <= MOST[what];
}
static const wchar_t *file(wchar_t *w) { wsprintfW(w, L"%smap-look", core->data); return w; }

void looks_remembered(void)
{
  wchar_t w[300];
  DWORD n = 0;
  signed char *v = has_mark(L"map-look") ? ihu_read_file(file(w), &n) : 0;
  int ok = v && n >= LOOK_SIZE && n <= MAP_LOOKS, many = (int)n;      /* an earlier version had fewer, 0.8.3 no size yet: the rest is as if nothing was chosen */
  for (int i = 0; ok && i < many; i++) ok = good(i, v[i]);      /* all or nothing: half a file is none */
  for (int i = 0; ok && i < many; i++) dim_looks[i] = v[i];
  if (v) ihu_free(v);
}

void dim_look(int what, int value)
{
  wchar_t w[300];
  signed char v[MAP_LOOKS];
  DWORD put = 0;
  if (!good(what, value) || dim_looks[what] == value) return;
  dim_looks[what] = value;
  for (int i = 0; i < MAP_LOOKS; i++) v[i] = (signed char)dim_looks[i];
  HANDLE h = CreateFileW(file(w), GENERIC_WRITE, 0, 0, CREATE_ALWAYS, FILE_ATTRIBUTE_NORMAL, 0);
  if (h == INVALID_HANDLE_VALUE || !WriteFile(h, v, sizeof v, &put, 0) || put != sizeof v) LOGE("[map] map-look cannot be written, error %u", GetLastError());
  if (h != INVALID_HANDLE_VALUE) CloseHandle(h);
  map_look_new(what != LOOK_ZOOM && what != LOOK_SIZE && what != LOOK_THEME);
}

/* What can be seen of the picture between the gauges, measured on a photo of the test colours: 463 of the 640 dots at the narrowest place, in the middle. An
 * iPhone puts the turn card at the side from 660 * 0.153 mm / (115 mm / 640) = 562 dots on, and above the map only if 0.3 of the height is more than
 * 115 * 0.153 / (115 / 640) = 98 dots, so at least 327.
 *
 * So it lays the page out in units of 0.153 mm: the larger the display is said to be, the smaller is all that it draws there. That is the way to a thinner border around
 * the turn, for which it has no setting of its own: the writing shrinks with it. 115 mm: as many dots in a millimetre as on the middle screen. The picture has 640 x 384 dots
 * with all of them, so none costs more. The gap above goes from 16 rows to 4 with it: the picture begins at the display's row 40, and from 34 on it can be seen (klusekP, on
 * photos of a V90). That the iPhone's turn card follows this has not been seen in a car yet.
 *
 * The display's theme lies over the picture, drawn by the display itself. Measured on photos of an S90 with an IHU 3.0, against the turn card and the time of arrival, which
 * fill rows 16 to 368. Minimalistic: rows 0 to 374 can be seen. Performance: it is dark down to row 15, half as bright as it should be at 44, clear from 57 on, and ends at
 * 374. So the turn begins at 42 there: its edge is in the shade, its writing 39 rows further down is not, and 328 rows are still enough for it to be above the map. The gauges
 * are wider there too, and cover the turn's lower corners but none of its writing; the time of arrival would have no room in less than 428 dots. Glass and Chrome Rings are
 * NOT measured: the owner of that car says that they cover as much as Performance. Seen in that car with Performance: the turn is clear from its upper edge on, and the time
 * of arrival is there, all of it. The gauges still cover the turn's lower corners */
void look_size(u32 *mm, u32 *safe)
{
  enum { SHADED_Y = 42, SHADED_ROWS = 328 };
  static const struct { u8 wide, high, y; u16 rows; } IS[SIZES] = { { 115, 69, 16, 352 }, { 144, 86, 4, 364 }, { 172, 103, 4, 364 } };
  int i = dim_looks[LOOK_SIZE];
  mm[0] = IS[i].wide; mm[1] = IS[i].high;
  int shaded = dim_looks[LOOK_THEME] != THEME_MINIMALISTIC;
  safe[0] = 96; safe[1] = shaded ? SHADED_Y : IS[i].y; safe[2] = 448; safe[3] = shaded ? SHADED_ROWS : IS[i].rows;
}

/* Without a layout an iPhone puts the turn card in a column at the side while it navigates, and moves the middle of the map away from that (0.10.1, in a car); it
 * keeps room for the column even where no card is shown. So the card is at the top unless something else is chosen. */
void look_address(char *to, u32 room)
{
  static const char *const SHOW[SHOWS] = { "", "/map", "/instructioncard" };
  static const char *const CARD[CARDS] = { "&maneuverLayout=topAligned", "&maneuverLayout=leftAligned", "&maneuverLayout=rightAligned", "" };
  int show = dim_looks[LOOK_SHOW];
  fmt(to, (int)room, "maps:/car/instrumentcluster%s?showETA=%s%s", SHOW[show], dim_looks[LOOK_ARRIVAL] ? "no" : "yes", show == SHOW_CARD ? "" : CARD[show == SHOW_MAP ? CARD_TOP : dim_looks[LOOK_CARD]]);
}
