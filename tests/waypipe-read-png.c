// Regression test for data transfer after wl_display_disconnect.
// Pipe stdout to sha256sum. Pass any argument to keep the connection.
#include "dc.h"
#include <stdio.h>
#include <string.h>
#include <unistd.h>
static struct wl_seat *seat;
static struct ext_data_control_manager_v1 *mgr;
static struct ext_data_control_offer_v1 *offer;
static void global(void *p, struct wl_registry *r, uint32_t id, const char *n,
                   uint32_t v) {
  if (!strcmp(n, "wl_seat"))
    seat = wl_registry_bind(r, id, &wl_seat_interface, 1);
  if (!strcmp(n, "ext_data_control_manager_v1"))
    mgr = wl_registry_bind(r, id, &ext_data_control_manager_v1_interface, 1);
}
static void sel(void *p, struct ext_data_control_device_v1 *d,
                struct ext_data_control_offer_v1 *a) {
  offer = a;
}
static void ignore_offer(void *p, struct ext_data_control_device_v1 *d,
                         struct ext_data_control_offer_v1 *a) {}
static void ignore_done(void *p, struct ext_data_control_device_v1 *d) {}
static void ignore_remove(void *p, struct wl_registry *r, uint32_t id) {}
int main(int argc, char **argv) {
  struct wl_display *d = wl_display_connect(NULL);
  if (!d)
    return 1;
  struct wl_registry *r = wl_display_get_registry(d);
  struct wl_registry_listener l = {global, ignore_remove};
  wl_registry_add_listener(r, &l, NULL);
  if (wl_display_roundtrip(d) < 0 || !seat || !mgr)
    return 2;
  struct ext_data_control_device_v1 *dev =
      ext_data_control_manager_v1_get_data_device(mgr, seat);
  struct ext_data_control_device_v1_listener dl = {ignore_offer, sel,
                                                   ignore_done, ignore_offer};
  ext_data_control_device_v1_add_listener(dev, &dl, NULL);
  if (wl_display_roundtrip(d) < 0 || !offer)
    return 3;
  int f[2];
  if (pipe(f))
    return 4;
  ext_data_control_offer_v1_receive(offer, "image/png", f[1]);
  close(f[1]);
  if (wl_display_roundtrip(d) < 0)
    return 5;
  if (argc == 1)
    wl_display_disconnect(d);
  char buf[8192];
  int n, total = 0;
  while ((n = read(f[0], buf, sizeof buf)) > 0) {
    total += n;
    if (fwrite(buf, 1, n, stdout) != n)
      return 6;
  }
  if (argc > 1)
    wl_display_disconnect(d);
  fprintf(stderr, "%d bytes\n", total);
  return n < 0 || total == 0;
}
