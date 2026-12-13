// Stadium effects ported from Football Lab. See stadiumfx.hpp.

#include "stadiumfx.hpp"

#include <cmath>
#include <cstring>
#include <fstream>
#include <sstream>

#include <SDL2/SDL_image.h>

#include "base/log.hpp"
#include "managers/environmentmanager.hpp"
#include "managers/resourcemanagerpool.hpp"

namespace {

  // Football Lab blinks the boards 6 times a second for 6 s after a goal.
  const unsigned long goalShowTime_ms = 6000;
  const unsigned long updateInterval_ms = 33;

  SDL_Surface *LoadRGB(const std::string &file) {
    SDL_Surface *loaded = IMG_Load(file.c_str());
    if (!loaded) return 0;
    SDL_Surface *rgb = SDL_ConvertSurfaceFormat(loaded, SDL_PIXELFORMAT_RGB24, 0);
    SDL_FreeSurface(loaded);
    return rgb;
  }

}

LedScroller::LedScroller() : strip(0), altStrip(0), extraStrip(0), window(0), pixelsPerSecond(0), lastOffset(-1), lastAlt(0), lastBrightness(-1) {
}

LedScroller::~LedScroller() {
  if (strip) SDL_FreeSurface(strip);
  if (altStrip) SDL_FreeSurface(altStrip);
  if (extraStrip) SDL_FreeSurface(extraStrip);
  if (window) SDL_FreeSurface(window);
}

bool LedScroller::Load(const std::string &textureIdent, const std::string &stripFile, const std::string &altStripFile, int windowWidth, float pixelsPerSecond) {
  this->textureIdent = textureIdent;
  this->pixelsPerSecond = pixelsPerSecond;
  strip = LoadRGB(stripFile);
  if (!strip) {
    Log(e_Warning, "LedScroller", "Load", "Could not load " + stripFile);
    return false;
  }
  if (!altStripFile.empty()) {
    altStrip = LoadRGB(altStripFile);
    if (altStrip && altStrip->h != strip->h) {
      SDL_FreeSurface(altStrip);
      altStrip = 0;
    }
  }
  window = SDL_CreateRGBSurfaceWithFormat(0, windowWidth, strip->h, 24, SDL_PIXELFORMAT_RGB24);
  return window != 0;
}

void LedScroller::LoadExtra(const std::string &extraStripFile) {
  if (!strip) return;
  extraStrip = LoadRGB(extraStripFile);
  if (extraStrip && extraStrip->h != strip->h) {
    SDL_FreeSurface(extraStrip);
    extraStrip = 0;
  }
}

void LedScroller::Compose(SDL_Surface *source, int offset, float brightness) {
  int w = window->w;
  int sw = source->w;
  SDL_LockSurface(source);
  SDL_LockSurface(window);
  for (int y = 0; y < window->h; y++) {
    unsigned char *dst = (unsigned char*)window->pixels + y * window->pitch;
    const unsigned char *src = (const unsigned char*)source->pixels + y * source->pitch;
    int x = 0;
    while (x < w) {
      int sx = (offset + x) % sw;
      int run = std::min(w - x, sw - sx);
      memcpy(dst + x * 3, src + sx * 3, run * 3);
      x += run;
    }
    if (brightness < 0.999f) {
      for (int i = 0; i < w * 3; i++) dst[i] = (unsigned char)(dst[i] * brightness);
    }
  }
  SDL_UnlockSurface(window);
  SDL_UnlockSurface(source);
}

void LedScroller::Update(unsigned long time_ms, int showAlt, float brightness) {
  if (!window) return;

  if (!texture) {
    bool found = false;
    texture = ResourceManagerPool::GetInstance().GetManager<Texture>(e_ResourceType_Texture)->FindExisting(textureIdent, found);
    if (!found || !texture) {
      texture.reset();
      return; // geometry not uploaded yet
    }
  }

  SDL_Surface *source = strip;
  if (showAlt == 1 && altStrip) source = altStrip;
  if (showAlt == 2 && extraStrip) source = extraStrip;
  int offset = int(std::fmod(time_ms * 0.001f * pixelsPerSecond, (float)source->w));
  if (offset == lastOffset && showAlt == lastAlt && brightness == lastBrightness) return;
  lastOffset = offset;
  lastAlt = showAlt;
  lastBrightness = brightness;

  Compose(source, offset, brightness);
  texture->resourceMutex.lock();
  texture->GetResource()->UpdateTexture(window, false, true);
  texture->resourceMutex.unlock();
}

// --- crowd -------------------------------------------------------------------

namespace {
  const int crowdFrames = 8;
  // mask codes written by tools/crowd_gen.py
  const int maskA1 = 255, maskA2 = 200, maskB1 = 150, maskB2 = 100;
  const float greyShirt = 205.0f;

  SDL_Surface *LoadRGBA(const std::string &file) {
    SDL_Surface *loaded = IMG_Load(file.c_str());
    if (!loaded) return 0;
    SDL_Surface *rgba = SDL_ConvertSurfaceFormat(loaded, SDL_PIXELFORMAT_RGBA32, 0);
    SDL_FreeSurface(loaded);
    return rgba;
  }

  int NearestCode(int value) {
    const int codes[5] = { 0, maskB2, maskB1, maskA2, maskA1 };
    int best = 0;
    for (int i = 1; i < 5; i++) if (abs(codes[i] - value) < abs(codes[best] - value)) best = i;
    return codes[best];
  }
}

CrowdAnimator::CrowdAnimator() {
  for (int v = 0; v < variantCount; v++) variants[v].lastFrame = -1;
}

CrowdAnimator::~CrowdAnimator() {
  for (int v = 0; v < variantCount; v++) {
    for (unsigned int i = 0; i < variants[v].frames.size(); i++) SDL_FreeSurface(variants[v].frames[i]);
  }
}

const char *CrowdAnimator::VariantIdent(int variant) {
  static const char *idents[variantCount] = {
    "media/textures/stadium/crowd_home.png",
    "media/textures/stadium/crowd_away.png",
    "media/textures/stadium/crowd_mixed.png"
  };
  return idents[variant];
}

bool CrowdAnimator::Load(const Vector3 colours[4]) {
  // per variant: which colour each mask code becomes (A1, A2, B1, B2)
  const int mapping[variantCount][4] = {
    { 0, 1, 0, 1 },   // home end: everybody in home colours
    { 2, 3, 2, 3 },   // away end
    { 0, 1, 2, 3 }    // side stands: both
  };
  for (int f = 0; f < crowdFrames; f++) {
    char name[96];
    snprintf(name, sizeof(name), "media/textures/crowd/frame_%02d_base.png", f);
    SDL_Surface *base = LoadRGBA(name);
    snprintf(name, sizeof(name), "media/textures/crowd/frame_%02d_mask.png", f);
    SDL_Surface *mask = LoadRGBA(name);
    if (!base || !mask || base->w != mask->w || base->h != mask->h) {
      Log(e_Warning, "CrowdAnimator", "Load", "Missing crowd frame " + std::string(name));
      if (base) SDL_FreeSurface(base);
      if (mask) SDL_FreeSurface(mask);
      return false;
    }
    for (int v = 0; v < variantCount; v++) {
      SDL_Surface *out = SDL_ConvertSurface(base, base->format, 0);
      SDL_LockSurface(out);
      SDL_LockSurface(mask);
      for (int y = 0; y < out->h; y++) {
        unsigned char *px = (unsigned char*)out->pixels + y * out->pitch;
        const unsigned char *mk = (const unsigned char*)mask->pixels + y * mask->pitch;
        for (int x = 0; x < out->w; x++) {
          int code = NearestCode(mk[x * 4]);
          int slot = -1;
          if (code == maskA1) slot = mapping[v][0];
          else if (code == maskA2) slot = mapping[v][1];
          else if (code == maskB1) slot = mapping[v][2];
          else if (code == maskB2) slot = mapping[v][3];
          if (slot < 0) continue;
          float shade = px[x * 4] / greyShirt;
          for (int c = 0; c < 3; c++) {
            px[x * 4 + c] = (unsigned char)std::min(255.0f, colours[slot].coords[c] * shade);
          }
        }
      }
      SDL_UnlockSurface(mask);
      SDL_UnlockSurface(out);
      variants[v].frames.push_back(out);
    }
    SDL_FreeSurface(base);
    SDL_FreeSurface(mask);
  }
  return true;
}

void CrowdAnimator::Update(unsigned long time_ms, bool cheerHome, bool cheerAway, float excitement) {
  bool cheer[variantCount] = { cheerHome, cheerAway, cheerHome || cheerAway };
  for (int v = 0; v < variantCount; v++) {
    Variant &var = variants[v];
    if ((int)var.frames.size() < crowdFrames) continue;
    if (!var.texture) {
      bool found = false;
      var.texture = ResourceManagerPool::GetInstance().GetManager<Texture>(e_ResourceType_Texture)->FindExisting(VariantIdent(v), found);
      if (!found || !var.texture) { var.texture.reset(); continue; }
    }
    int frame;
    if (cheer[v]) {
      frame = 4 + int((time_ms / 160 + v) % 4);
    } else {
      // tenser crowd near the goals: they clap and sway faster
      unsigned long step = excitement > 0.7f ? 220 : 380;
      frame = int((time_ms / step + v) % 4);
    }
    if (frame == var.lastFrame) continue;
    var.lastFrame = frame;
    var.texture->resourceMutex.lock();
    var.texture->GetResource()->UpdateTexture(var.frames[frame], true, true);
    var.texture->resourceMutex.unlock();
  }
}

// --- banners, flags and tifos ---------------------------------------------------

namespace {
  const unsigned long tifoInterval_ms = 100;
  // kickoff: raise in 2.5 s, hold until 20 s, lower in 1.5 s
  const float tifoRise_s = 2.5f, tifoKickoffHold_s = 20.0f, tifoGoalHold_s = 12.0f, tifoFall_s = 1.5f;

  float Envelope(float t, float hold) {
    if (t < 0) return 0;
    if (t < tifoRise_s) return t / tifoRise_s;
    if (t < hold) return 1;
    if (t < hold + tifoFall_s) return 1 - (t - hold) / tifoFall_s;
    return 0;
  }

  float Luma(const Vector3 &c) {
    return 0.299f * c.coords[0] + 0.587f * c.coords[1] + 0.114f * c.coords[2];
  }

  // cheap stable per-card noise in [0, 1)
  float Hash(int a, int b) {
    unsigned int h = (unsigned int)a * 374761393u + (unsigned int)b * 668265263u;
    h = (h ^ (h >> 13)) * 1274126177u;
    return (h ^ (h >> 16)) / 4294967296.0f;
  }
}

TifoAnimator::TifoAnimator() : start_ms(0) {
}

TifoAnimator::~TifoAnimator() {
  for (unsigned int i = 0; i < items.size(); i++) {
    if (items[i].coloured) SDL_FreeSurface(items[i].coloured);
    if (items[i].work) SDL_FreeSurface(items[i].work);
  }
}

bool TifoAnimator::Load(const Vector3 colours[4]) {
  struct Def { std::string name; Kind kind; int team; int hideWith; };
  std::vector<Def> defs;
  // tools/tifo_gen.py lists its textures, one per line: "<name> <banner|flag|tifo> <team>"
  std::ifstream list("media/textures/tifo/fx_items.txt");
  std::string line;
  while (std::getline(list, line)) {
    std::istringstream in(line);
    Def def;
    std::string kind;
    if (!(in >> def.name >> kind >> def.team) || def.name[0] == '#') continue;
    if (!(in >> def.hideWith)) def.hideWith = -1; // optional: hidden while that team's tifo is up
    def.kind = kind == "flag" ? e_Flag : (kind == "tifo" ? e_Tifo : e_Banner);
    defs.push_back(def);
  }
  if (defs.empty()) {
    const Def fallback[] = {
      { "banner_vamos_local", e_Banner, 0, -1 }, { "banner_barra_local", e_Banner, 0, -1 },
      { "banner_local_de_mi_vida", e_Banner, 0, -1 }, { "banner_siempre_contigo", e_Banner, -1, -1 },
      { "banner_rival", e_Banner, 1, -1 }, { "banner_aguante_rival", e_Banner, 1, -1 },
      { "flag_home", e_Flag, 0, -1 }, { "flag_away", e_Flag, 1, -1 },
      { "tifo_home", e_Tifo, 0, -1 }, { "tifo_away", e_Tifo, 1, -1 }
    };
    defs.assign(fallback, fallback + sizeof(fallback) / sizeof(fallback[0]));
  }
  for (unsigned int d = 0; d < defs.size(); d++) {
    std::string ident = "media/textures/tifo/" + defs[d].name + ".png";
    SDL_Surface *base = LoadRGBA(ident);
    SDL_Surface *mask = LoadRGBA("media/textures/tifo/" + defs[d].name + "_mask.png");
    if (!base || !mask || base->w != mask->w || base->h != mask->h) {
      Log(e_Warning, "TifoAnimator", "Load", "Missing " + ident);
      if (base) SDL_FreeSurface(base);
      if (mask) SDL_FreeSurface(mask);
      continue;
    }
    if (defs[d].team >= 0) {
      const Vector3 &primary = colours[defs[d].team * 2];
      const Vector3 &secondary = colours[defs[d].team * 2 + 1];
      // lettering on white: the darker kit colour, or near-black if both are pale
      Vector3 lettering = Luma(primary) <= Luma(secondary) ? primary : secondary;
      if (Luma(lettering) > 150.0f) lettering = Vector3(25, 25, 30);
      SDL_LockSurface(base);
      SDL_LockSurface(mask);
      for (int y = 0; y < base->h; y++) {
        unsigned char *px = (unsigned char*)base->pixels + y * base->pitch;
        const unsigned char *mk = (const unsigned char*)mask->pixels + y * mask->pitch;
        for (int x = 0; x < base->w; x++) {
          int code = mk[x * 4];
          if (code < 100) continue;
          const Vector3 &colour = code > 228 ? primary : (code > 175 ? secondary : lettering);
          float shade = px[x * 4] / greyShirt;
          for (int c = 0; c < 3; c++) px[x * 4 + c] = (unsigned char)std::min(255.0f, colour.coords[c] * shade);
        }
      }
      SDL_UnlockSurface(mask);
      SDL_UnlockSurface(base);
    }
    SDL_FreeSurface(mask);
    Item item;
    item.ident = ident;
    item.kind = defs[d].kind;
    item.team = defs[d].team;
    item.hideWith = defs[d].hideWith;
    item.coloured = base;
    item.work = SDL_ConvertSurface(base, base->format, 0);
    item.lastReveal = -1;
    items.push_back(item);
  }
  return !items.empty();
}

float TifoAnimator::TifoReveal(int team, unsigned long time_ms, int goalTeamID, unsigned long goalStart_ms) const {
  float reveal = Envelope((time_ms - start_ms) * 0.001f - 1.0f, tifoKickoffHold_s);
  if (goalStart_ms > 0 && goalTeamID == team) {
    reveal = std::max(reveal, Envelope((time_ms - goalStart_ms) * 0.001f - 0.8f, tifoGoalHold_s));
  }
  return reveal;
}

void TifoAnimator::DrawBanner(Item &item, float t, bool hidden) {
  // the cloth sags between the rope eyelets and the wind runs along it
  SDL_Surface *src = item.coloured, *dst = item.work;
  SDL_LockSurface(src);
  SDL_LockSurface(dst);
  int w = src->w, h = src->h;
  std::vector<float> shade(w);
  for (int x = 0; x < w; x++) {
    float u = x / (float)w;
    shade[x] = 1.0f + 0.10f * sinf(u * 23.0f - t * 2.3f) + 0.05f * sinf(u * 61.0f + t * 3.7f);
  }
  for (int y = 0; y < h; y++) {
    const unsigned char *s = (const unsigned char*)src->pixels + y * src->pitch;
    unsigned char *o = (unsigned char*)dst->pixels + y * dst->pitch;
    for (int x = 0; x < w; x++) {
      for (int c = 0; c < 3; c++) o[x * 4 + c] = (unsigned char)std::min(255.0f, s[x * 4 + c] * shade[x]);
      o[x * 4 + 3] = hidden ? 0 : s[x * 4 + 3];
    }
  }
  SDL_UnlockSurface(dst);
  SDL_UnlockSurface(src);
}

void TifoAnimator::DrawFlag(Item &item, float t, bool lowered) {
  // pole fixed on the left; the cloth columns move up and down more and more
  // towards the free edge, and the folds catch the light
  SDL_Surface *src = item.coloured, *dst = item.work;
  SDL_LockSurface(src);
  SDL_LockSurface(dst);
  int w = src->w, h = src->h;
  const int poleRight = 11;
  float amplitude = h * 0.05f;
  for (int x = 0; x < w; x++) {
    float free = x <= poleRight ? 0.0f : (x - poleRight) / (float)(w - poleRight);
    float phase = free * 7.0f - t * 6.5f;
    int dy = int(amplitude * free * sinf(phase));
    float shade = 1.0f + 0.22f * free * cosf(phase);
    for (int y = 0; y < h; y++) {
      unsigned char *o = (unsigned char*)dst->pixels + y * dst->pitch + x * 4;
      if (lowered) { o[3] = 0; continue; }
      int sy = y - dy;
      if (sy < 0 || sy >= h || x <= poleRight) sy = y;
      const unsigned char *s = (const unsigned char*)src->pixels + sy * src->pitch + x * 4;
      if (x <= poleRight) { memcpy(o, s, 4); continue; }
      for (int c = 0; c < 3; c++) o[c] = (unsigned char)std::min(255.0f, s[c] * shade);
      o[3] = s[3];
    }
  }
  SDL_UnlockSurface(dst);
  SDL_UnlockSurface(src);
}

void TifoAnimator::DrawTifo(Item &item, float t, float reveal) {
  // cards go up from the front row (bottom of the texture) to the back; each
  // column of fans is a little early or late, and raised cards wobble
  SDL_Surface *src = item.coloured, *dst = item.work;
  SDL_LockSurface(src);
  SDL_LockSurface(dst);
  int w = src->w, h = src->h;
  const int card = 16;
  int columns = (w + card - 1) / card, rows = (h + card - 1) / card;
  for (int cy = 0; cy < rows; cy++) {
    float rowFromFront = (rows - 1 - cy) / (float)rows;
    for (int cx = 0; cx < columns; cx++) {
      float jitter = (Hash(cx, 7) - 0.5f) * 0.12f + (Hash(cx, cy) - 0.5f) * 0.06f;
      bool up = reveal >= 0.999f || rowFromFront + jitter < reveal * 1.15f - 0.05f;
      float wobble = 1.0f + 0.07f * sinf(t * (2.0f + 2.5f * Hash(cy, cx)) + Hash(cx, cy) * 6.28f);
      for (int y = cy * card; y < std::min(h, (cy + 1) * card); y++) {
        const unsigned char *s = (const unsigned char*)src->pixels + y * src->pitch;
        unsigned char *o = (unsigned char*)dst->pixels + y * dst->pitch;
        for (int x = cx * card; x < std::min(w, (cx + 1) * card); x++) {
          if (!up) { o[x * 4 + 3] = 0; continue; }
          for (int c = 0; c < 3; c++) o[x * 4 + c] = (unsigned char)std::min(255.0f, s[x * 4 + c] * wobble);
          o[x * 4 + 3] = s[x * 4 + 3];
        }
      }
    }
  }
  SDL_UnlockSurface(dst);
  SDL_UnlockSurface(src);
}

void TifoAnimator::Update(unsigned long time_ms, int goalTeamID, unsigned long goalStart_ms) {
  if (start_ms == 0) start_ms = time_ms;
  float t = (time_ms - start_ms) * 0.001f;
  for (unsigned int i = 0; i < items.size(); i++) {
    Item &item = items[i];
    if (!item.texture) {
      bool found = false;
      item.texture = ResourceManagerPool::GetInstance().GetManager<Texture>(e_ResourceType_Texture)->FindExisting(item.ident, found);
      if (!found || !item.texture) { item.texture.reset(); continue; }
    }
    if (item.kind == e_Banner) {
      bool hidden = item.hideWith >= 0 && TifoReveal(item.hideWith, time_ms, goalTeamID, goalStart_ms) > 0.15f;
      if (hidden && item.lastReveal == 0) continue; // already hidden
      item.lastReveal = hidden ? 0 : 1;
      DrawBanner(item, t, hidden);
    }
    else if (item.kind == e_Flag) {
      // the fans under the tifo hold cards, not flags
      bool lowered = TifoReveal(item.team, time_ms, goalTeamID, goalStart_ms) > 0.15f;
      DrawFlag(item, t, lowered);
    }
    else {
      float reveal = TifoReveal(item.team, time_ms, goalTeamID, goalStart_ms);
      if (reveal <= 0 && item.lastReveal == 0) continue; // already hidden
      item.lastReveal = reveal;
      DrawTifo(item, t, reveal);
    }
    item.texture->resourceMutex.lock();
    item.texture->GetResource()->UpdateTexture(item.work, true, true);
    item.texture->resourceMutex.unlock();
  }
}

// --- stadium ------------------------------------------------------------------

StadiumFX::StadiumFX() : goalTeamID(-1), previousGoalScored(false), goalStart_ms(0), lastUpdate_ms(0), lastTifo_ms(0) {
}

StadiumFX::~StadiumFX() {
}

void StadiumFX::Load(const Vector3 teamColours[4]) {
  crowd.Load(teamColours);
  tifos.Load(teamColours);
  // boards: 16 m x 1 m, 128 px per metre; Football Lab scrolls them at ~1.26 m/s
  boards.Load("media/textures/led/board.png", "media/textures/led/strip_normal.png", "media/textures/led/strip_goal.png", 2048, 161.0f);
  boards.LoadExtra("media/textures/led/strip_penal.png"); // hackathon: the penalty, presented by Pragmatic and Holistec
  // ring between the tiers: one texture repeat is ~132 m, 40 px per metre
  ring.Load("media/objects/stadiums/test/abstractads.png", "media/objects/stadiums/test/abstractads.png", "", 5280, 50.0f);
}

void StadiumFX::Process(bool goalScored, int scoringTeamID, float excitement, bool penalty) {
  unsigned long now = EnvironmentManager::GetInstance().GetTime_ms();

  if (goalScored && !previousGoalScored) {
    goalStart_ms = now;
    goalTeamID = scoringTeamID;
  }
  previousGoalScored = goalScored;

  if (now - lastUpdate_ms < updateInterval_ms) return;
  lastUpdate_ms = now;

  bool goalShow = goalStart_ms > 0 && now - goalStart_ms < goalShowTime_ms;
  float brightness = 1.0f;
  if (goalShow) brightness = ((now - goalStart_ms) / 167) % 2 == 0 ? 1.0f : 0.55f;

  boards.Update(now, goalShow ? 1 : (penalty ? 2 : 0), brightness);
  ring.Update(now, 0, 1.0f);

  // fans celebrate for 10 s after their team scores
  bool crowdCheer = goalStart_ms > 0 && now - goalStart_ms < 10000;
  crowd.Update(now, crowdCheer && goalTeamID == 0, crowdCheer && goalTeamID == 1, excitement);

  if (now - lastTifo_ms >= tifoInterval_ms) {
    lastTifo_ms = now;
    tifos.Update(now, goalTeamID, goalStart_ms);
  }
}
