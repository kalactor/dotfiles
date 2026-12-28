// Perilune. Orthographic lunar globe with relief from NASA LRO data. See README.md.
#include <algorithm>
#include <cairo.h>
#include <cmath>
#include <cstdio>
#include <glm/glm.hpp>
#include <jpeglib.h>
#include <random>
#include <string_view>
#include <tiffio.h>
using namespace glm;

using V = dvec3;
const double pi = M_PI, tau = 2 * pi;
const int W = 3840, H = 2160;
float elevation[2880][5760];
unsigned char albedo[2048][4096][3];
uint32_t buffer[H][W];
double sat(double a) { return std::clamp(a, 0., 1.); }
double height(double u, double v) {
  double a = u * 5760, b = v * 2880;
  int x = (int)a % 5760, y = std::clamp((int)b, 0, 2878);
  int r = (x + 1) % 5760;
  return mix(mix(elevation[y][x], elevation[y][r], a - floor(a)),
             mix(elevation[y + 1][x], elevation[y + 1][r], a - floor(a)), b - floor(b));
}
V moon(V n, bool dark, bool horizon) {
  double lon = atan2(n.x, n.z), lat = asin(n.y);
  double u = fract(lon / tau + (horizon ? 0.98 : 0.513)),
         v = std::clamp(.5 - lat / pi + .015, .002, .998);

  // Tangent-plane slopes of the LOLA terrain. Exaggerate the relief for print.
  double d = 1. / 5760;
  double du = (height(fract(u + d), v) - height(fract(u - d + 1), v)) /
              (2 * 1.895 * std::max(.1, cos(lat)));
  double dv = (height(u, v - 2 * d) - height(u, v + 2 * d)) / (2 * 1.895);
  V east = normalize(cross(V(0, 1, 0), n));
  V normal = normalize(n - (east * du + cross(n, east) * dv) * (horizon ? 1.85 : 2.55));
  V light = normalize(horizon ? V(-.96, .28, .05) : (dark ? V(-.93, .36, .15) : V(-.85, .49, .59)));
  double sun = dot(n, light), lit = std::max(0., dot(normal, light));
  int x = (int)(4096 * u), y = (int)(2048 * v);
  auto c = albedo[y][x];
  double alb = std::clamp((c[0] + c[1] + c[2]) / 390., .12, 1.9);
  double val = pow(lit / (std::max(.15, n.z) + std::max(0., sun) + .12), .65) * 1.62 * alb;
  val *= smoothstep(-.075, .07, sun);
  double edge = pow(1 - n.z, 5);
  V shade = dark ? V(16, 19, 33) + V(13, 15, 23) * (alb - .65)
                 : V(34, 40, 52) + V(26, 27, 34) * (alb - .65);
  V tint = dark ? V(253, 226, 194) : V(232, 222, 199);
  V rock = mix(shade, tint, sat(val * .91)) + V(36, 41, 46) * std::max(0., val - 1.10);
  rock += edge * V(12, 13, 16);
  rock += V(1, .26, .08) * std::max(0., sun) * edge * 32.;
  return rock;
}
// The CGI Moon Kit has several sample formats and resolutions. Only read
// the two files named in the credits, and check their row sizes before use.
template <class Row, size_t Rows>
bool load(const char *path, Row (&map)[Rows], int width, int bits, int samples, int format) {
  TIFF *t = TIFFOpen(path, "r");
  if (!t)
    return false;
  uint32_t w = 0, h = 0;
  uint16_t b = 0, n = 0, f = 0;
  TIFFGetField(t, TIFFTAG_IMAGEWIDTH, &w);
  TIFFGetField(t, TIFFTAG_IMAGELENGTH, &h);
  TIFFGetFieldDefaulted(t, TIFFTAG_BITSPERSAMPLE, &b);
  TIFFGetFieldDefaulted(t, TIFFTAG_SAMPLESPERPIXEL, &n);
  TIFFGetFieldDefaulted(t, TIFFTAG_SAMPLEFORMAT, &f);
  bool ok = w == width && h == Rows && b == bits && n == samples && f == format &&
            TIFFScanlineSize(t) == sizeof(Row);
  for (size_t i = 0; ok && i < Rows; i++)
    ok = TIFFReadScanline(t, map[i], i) == 1;
  TIFFClose(t);
  if (!ok)
    fprintf(stderr, "Unexpected or unreadable map: %s\n", path);
  return ok;
}

int main(int argc, char **argv) {
  using std::string_view;
  if (argc != 4 || (string_view(argv[1]) != "light" && string_view(argv[1]) != "dark") ||
      (string_view(argv[2]) != "globe" && string_view(argv[2]) != "horizon")) {
    fprintf(stderr, "Usage: render light|dark globe|horizon OUTPUT.jpg\n");
    return 2;
  }
  bool dark = string_view(argv[1]) == "dark", horizon = string_view(argv[2]) == "horizon";
  if (!load("ldem_16.tif", elevation, 5760, 32, 1, SAMPLEFORMAT_IEEEFP) ||
      !load("lroc_color_poles_4k.tif", albedo, 4096, 8, 3, SAMPLEFORMAT_UINT))
    return 1;
  double cx = horizon ? 950 : 1250, cy = horizon ? 2600 : 551, radius = horizon ? 2110 : 326;
#pragma omp parallel for schedule(dynamic)
  for (int y = 0; y < H; y++) {
    std::mt19937 rng(y + 75);
    std::normal_distribution<double> noise(0., dark ? 1.12 : 1.75);
    for (int x = 0; x < W; x++) {
      double X = x / 2., Y = y / 2., sx = (X - cx) / radius, sy = (cy - Y) / radius,
             r = hypot(sx, sy);
      double g = exp(-pow((X - 1030) / 500, 2) - pow((Y - 447) / 475, 2));
      double w = exp(-pow((X - 1540) / 800, 2) - pow((Y - 935) / 490, 2));
      double v = pow(hypot(X / 1450 - .69, Y / 1250 - .42), 2);
      V bg = dark ? V(13, 17, 29) + V(28, 27, 36) * g + V(25, 10, 9) * w - V(6, 7, 9) * v
                  : V(244, 239, 226) + V(4, 4, 5) * g - V(8, 13, 16) * w - V(8, 8, 7) * v;
      if (dark)
        bg += V(1., .72, .47) * exp(-fabs(r - 1) * (horizon ? 26 : 6)) *
              std::max(0., -.75 * sx + .45 * sy) * 23.;
      if (r < 1) {
        V n(sx, sy, sqrt(1 - r * r));
        bg = mix(bg, moon(n, dark, horizon), sat((1 - r) * radius * 2.));
      } else if (dark && rng() % 5900 == 0)
        bg += V(double(22 + (rng() % 123)));
      bg += noise(rng);
      auto ch = [](double z) { return unsigned(std::clamp(z, 0., 255.)); };
      buffer[y][x] = 0xff000000 | (ch(bg.x) << 16) | (ch(bg.y) << 8) | ch(bg.z);
    }
  }
  cairo_surface_t *s =
      cairo_image_surface_create_for_data((unsigned char *)buffer, CAIRO_FORMAT_RGB24, W, H, W * 4);
  cairo_t *cr = cairo_create(s);
  cairo_scale(cr, 2, 2);
  cairo_translate(cr, cx, cy);
  auto color = [&](bool accent, double opacity) {
    V col = accent ? (dark ? V(255, 111, 63) : V(204, 65, 21))
                   : (dark ? V(246, 227, 201) : V(32, 42, 58));
    cairo_set_source_rgba(cr, col.x / 255, col.y / 255, col.z / 255, opacity);
  };
  auto circle = [&](double x, double y, double rad, double line) {
    cairo_new_path(cr);
    cairo_arc(cr, x, y, rad, 0, tau);
    if (line) {
      cairo_set_line_width(cr, line);
      cairo_stroke(cr);
    } else
      cairo_fill(cr);
  };
  auto line = [&](double x, double y, double u, double v, double width) {
    cairo_move_to(cr, x, y);
    cairo_line_to(cr, u, v);
    cairo_set_line_width(cr, width);
    cairo_stroke(cr);
  };
  if (!horizon) {
    color(false, .27);
    circle(0, 0, 365, .65);
    color(false, .12);
    circle(0, 0, 442, .7);
    for (int i = 0; i < 360; i++) {
      double a = i * pi / 180., k = i % 30 == 0 ? 17 : i % 5 == 0 ? 8 : 3;
      color(false, i % 5 == 0 ? .62 : .30);
      line(365 * cos(a), 365 * sin(a), (365 + k) * cos(a), (365 + k) * sin(a),
           i % 30 == 0 ? 1.4 : .75);
    }
    for (int j = 0; j < 4; j++) {
      color(false, .36);
      line(395, 0, 455, 0, .7);
      line(442, -5, 442, 5, .9);
      cairo_rotate(cr, pi / 2);
    }
    // Inclined orbit. Its descending arc disappears behind the globe.
    cairo_rotate(cr, -.49);
    double a = 590, b = 132;
    for (int i = 0; i < 2; i++) {
      if (i == 1) {
        cairo_save(cr);
        cairo_rectangle(cr, -800, -800, 1600, 1600);
        cairo_arc_negative(cr, 0, 0, radius, tau, 0);
        cairo_set_fill_rule(cr, CAIRO_FILL_RULE_EVEN_ODD);
        cairo_clip(cr);
      }
      color(true, 1);
      cairo_save(cr);
      cairo_scale(cr, a, b);
      cairo_arc(cr, 0, 0, 1, i * pi, (i + 1) * pi);
      cairo_restore(cr);
      cairo_set_line_width(cr, 1.65);
      cairo_stroke(cr);
      if (i == 1)
        cairo_restore(cr);
    }
    double theta = 2.49, x = a * cos(theta), y = b * sin(theta);
    color(true, .22);
    circle(x, y, 21, 0);
    color(true, 1);
    circle(x, y, 10, 0);
    color(false, .45);
    circle(x, y, 26, .8);
    color(true, 1);
    circle(a * cos(.42), b * sin(.42), 4.8, 0);
    circle(-a, 0, 3.2, 0);
    cairo_rotate(cr, .49);
  } else {
    color(true, .83);
    circle(0, 0, radius + 54, 1.45);
    color(false, .29);
    circle(0, 0, radius + 130, .8);
    color(true, 1);
    circle(390, -sqrt(pow(radius + 54, 2) - 390 * 390), 8, 0);
  }
  // Sparse registration marks, kept well inside a 16:9 panel.
  for (double X : {60., 1860.})
    for (double Y : {100., 1020.}) {
      color(false, .44);
      line(X - cx - 6, Y - cy, X - cx + 6, Y - cy, 1);
      line(X - cx, Y - cy - 6, X - cx, Y - cy + 6, 1);
    }
  cairo_destroy(cr);
  cairo_surface_destroy(s);
  jpeg_compress_struct jpg{};
  jpeg_error_mgr err{};
  jpg.err = jpeg_std_error(&err);
  jpeg_create_compress(&jpg);
  FILE *out = fopen(argv[3], "wb");
  if (!out) {
    perror(argv[3]);
    return 1;
  }
  jpeg_stdio_dest(&jpg, out);
  jpg.image_width = W;
  jpg.image_height = H;
  jpg.input_components = 4;
  jpg.in_color_space = JCS_EXT_BGRX;
  jpeg_set_defaults(&jpg);
  jpeg_set_quality(&jpg, 95, TRUE);
  jpeg_start_compress(&jpg, TRUE);
  while (jpg.next_scanline < H) {
    auto row = (unsigned char *)buffer[jpg.next_scanline];
    jpeg_write_scanlines(&jpg, &row, 1);
  }
  jpeg_finish_compress(&jpg);
  jpeg_destroy_compress(&jpg);
  fclose(out);
}
