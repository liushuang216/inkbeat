// Camera looks down -Z. Each sample retains the nearest triangle's reciprocal
// depth and ink group. No global frame state or material-specific constants.
#include <algorithm>
#include <cmath>
#include <cstdint>
#include <vector>

using Byte = std::uint8_t;

namespace {
struct Point { double x, y, z; };  // camera space, z is positive distance
struct Pixel { double x, y, d; };  // d = 1 / z

struct Plate {
    int w, h;
    double focal;
    float* depth;
    Byte* labels;

    Pixel project(Point p) const {
        double d = 1 / p.z;
        return {0.5 * (w - 1) + p.x * focal * d,
                0.5 * (h - 1) - p.y * focal * d, d};
    }

    void triangle(Pixel a, Pixel b, Pixel c, Byte group) {
        double left = std::max(0., std::min({a.x, b.x, c.x}));
        double right = std::min(w - 1., std::max({a.x, b.x, c.x}));
        double top = std::max(0., std::min({a.y, b.y, c.y}));
        double bottom = std::min(h - 1., std::max({a.y, b.y, c.y}));
        if (left > right || top > bottom) return;
        double bx = b.x - a.x, by = b.y - a.y, cx = c.x - a.x, cy = c.y - a.y;
        double det = bx * cy - cx * by;
        if (!std::isfinite(det) || std::abs(det) < 1e-10) return;
        double ux = cy / det, uy = -cx / det, vx = -by / det, vy = bx / det;
        int x0 = int(std::ceil(left)), x1 = int(right);
        for (int y = int(std::ceil(top)); y <= int(bottom); ++y) {
            double u0 = (x0 - a.x) * ux + (y - a.y) * uy;
            double v0 = (x0 - a.x) * vx + (y - a.y) * vy;
            int j = y * w + x0;
            for (int x = x0; x <= x1; ++x, ++j) {
                double u = u0 + (x - x0) * ux, v = v0 + (x - x0) * vx;
                if (u < -1e-8 || v < -1e-8 || u + v > 1.00000001) continue;
                float d = float(a.d + (b.d - a.d) * u + (c.d - a.d) * v);
                if (d > depth[j]) {
                    depth[j] = d;
                    labels[j] = group;
                }
            }
        }
    }
};
}  // namespace

extern "C" int draw(int w, int h, double focal, double clip, float* depth,
                    Byte* labels, int nv, const float* vertices, int nt,
                    const std::int32_t* indices, const double* m, Byte group) {
    Plate plate{w, h, focal, depth, labels};
    try {
        std::vector<Point> view(nv);
        std::vector<Pixel> screen(nv);
        for (int i = 0; i < nv; ++i) {
            const float* v = vertices + 3 * i;
            auto row = [&](int k) {
                return m[k]*v[0] + m[k+1]*v[1] + m[k+2]*v[2] + m[k+3];
            };
            auto& p = view[i];
            p = {row(0), row(4), -row(8)};
            if (!std::isfinite(p.x + p.y + p.z)) return 2;
            if (p.z >= clip) screen[i] = plate.project(p);
        }
        for (int i = 0; i < nt; ++i) {
            auto f = indices + 3 * i;
            int visible = 0;
            for (int k = 0; k < 3; ++k) {
                if (f[k] < 0 || f[k] >= nv) return 1;
                visible += view[f[k]].z >= clip;
            }
            if (visible == 0) continue;
            if (visible == 3) {
                plate.triangle(screen[f[0]], screen[f[1]], screen[f[2]], group);
                continue;
            }
            // Clip before perspective division. An intersected triangle can
            // become a quad, particularly during a fast push through a ring.
            Pixel cut[4];
            int n = 0;
            for (int k = 0; k < 3; ++k) {
                Point p = view[f[k]], q = view[f[(k + 1) % 3]];
                if (p.z >= clip) cut[n++] = screen[f[k]];
                if ((p.z >= clip) == (q.z >= clip)) continue;
                double t = (clip - p.z) / (q.z - p.z);
                cut[n++] = plate.project({p.x+t*(q.x-p.x), p.y+t*(q.y-p.y), clip});
            }
            for (int j = 1; j + 1 < n; ++j)
                plate.triangle(cut[0], cut[j], cut[j+1], group);
        }
    } catch (...) { return 3; }
    return 0;
}

// Mark only shared visible edges. A thin strip of paper between two objects
// must never cause a line to appear, even when it is narrower than the pen.
extern "C" void ink(int w, int h, const float* depth, const Byte* labels,
                    const Byte* rules, const Byte* colors, double pen,
                    int ss, Byte* samples, Byte* output) {
    for (int i = 0; i < w*h; ++i) samples[i] = colors[labels[i]];
    int r = int(std::ceil(pen)) - 1;
    if (pen > 0) {
        for (int y = 0; y < h; ++y) {
            for (int x = 0; x < w; ++x) {
                int i = y*w + x;
                Byte back = labels[i];
                if (!back) continue;
                auto seam = [&](int j) {
                    return rules[256*back + labels[j]] && depth[j] > depth[i];
                };
                if (!((x && seam(i-1)) || (x+1 < w && seam(i+1)) ||
                      (y && seam(i-w)) || (y+1 < h && seam(i+w)))) continue;
                for (int dy = -r; dy <= r; ++dy) {
                    if (y+dy < 0 || y+dy >= h) continue;
                    for (int dx = -r; dx <= r; ++dx) {
                        if (x+dx < 0 || x+dx >= w || dx*dx+dy*dy >= pen*pen) continue;
                        int k = i + dy*w + dx;
                        if (labels[k] == back) samples[k] = 255;
                    }
                }
            }
        }
    }
    for (int y = 0; y < h; y += ss) {
        for (int x = 0; x < w; x += ss) {
            int sum = 0;
            for (int j = 0; j < ss; ++j)
                for (int i = 0; i < ss; ++i) sum += samples[(y+j)*w+x+i];
            *output++ = Byte((sum + ss*ss/2) / (ss*ss));
        }
    }
}
