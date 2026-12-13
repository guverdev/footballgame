// Stadium effects ported from Football Lab: scrolling LED boards that switch
// to a blinking "¡GOOOOL!" after a goal, and the LED ribbon between the tiers.

#ifndef _HPP_STADIUMFX
#define _HPP_STADIUMFX

#include <string>
#include <vector>

#include <SDL2/SDL.h>

#include "types/resource.hpp"
#include "systems/graphics/resources/texture.hpp"
#include "base/math/vector3.hpp"

using namespace blunted;

// A texture whose content is a window that slides over a wider strip image.
class LedScroller {

  public:
    LedScroller();
    ~LedScroller();

    // textureIdent: the file name the stadium mesh uses for this texture.
    // stripFile: the wide image to scroll; windowWidth: the texture width.
    bool Load(const std::string &textureIdent, const std::string &stripFile, const std::string &altStripFile, int windowWidth, float pixelsPerSecond);
    // a third strip, shown while a penalty is being taken (show == 2)
    void LoadExtra(const std::string &extraStripFile);
    // show: 0 the normal strip, 1 the alternative (goal), 2 the extra (penalty)
    void Update(unsigned long time_ms, int show, float brightness);

  protected:
    void Compose(SDL_Surface *strip, int offset, float brightness);

    std::string textureIdent;
    SDL_Surface *strip;
    SDL_Surface *altStrip;
    SDL_Surface *extraStrip;
    SDL_Surface *window;
    float pixelsPerSecond;
    boost::intrusive_ptr < Resource<Texture> > texture;
    int lastOffset;
    int lastAlt;
    float lastBrightness;
};

// The crowd on the seat strips: 8 frames (4 waiting, 4 celebrating) drawn
// offline with a team-colour mask, coloured here with the real kit colours.
// Three textures: home end, away end and the mixed side stands.
class CrowdAnimator {

  public:
    CrowdAnimator();
    ~CrowdAnimator();

    // colours: home primary, home secondary, away primary, away secondary (0..255)
    bool Load(const Vector3 colours[4]);
    void Update(unsigned long time_ms, bool cheerHome, bool cheerAway, float excitement);

    static const int variantCount = 3;
    static const char *VariantIdent(int variant);

  protected:
    struct Variant {
      std::vector<SDL_Surface*> frames;
      boost::intrusive_ptr < Resource<Texture> > texture;
      int lastFrame;
    };
    Variant variants[variantCount];
};

// Football Lab's banners (trapos), barra flags and the giant card tifo.
// Textures from tools/tifo_gen.py, recoloured with the kit colours; banners
// ripple, flags wave and each end raises its tifo row by row at kickoff and
// after its team scores.
class TifoAnimator {

  public:
    TifoAnimator();
    ~TifoAnimator();

    bool Load(const Vector3 colours[4]);
    void Update(unsigned long time_ms, int goalTeamID, unsigned long goalStart_ms);

  protected:
    enum Kind { e_Banner, e_Flag, e_Tifo };
    struct Item {
      std::string ident;
      Kind kind;
      int team; // 0 home, 1 away, -1 fixed colours
      int hideWith; // banners: hidden while this team's tifo is up (-1 never)
      SDL_Surface *coloured;
      SDL_Surface *work;
      boost::intrusive_ptr < Resource<Texture> > texture;
      float lastReveal;
    };
    float TifoReveal(int team, unsigned long time_ms, int goalTeamID, unsigned long goalStart_ms) const;
    void DrawBanner(Item &item, float t, bool hidden);
    void DrawFlag(Item &item, float t, bool lowered);
    void DrawTifo(Item &item, float t, float reveal);

    std::vector<Item> items;
    unsigned long start_ms;
};

class StadiumFX {

  public:
    StadiumFX();
    ~StadiumFX();

    void Load(const Vector3 teamColours[4]);

    // Call once per game step (10 ms). goalTeamID: 0 or 1, the side that scored.
    void Process(bool goalScored, int goalTeamID, float excitement, bool penalty = false);

  protected:
    LedScroller boards;
    LedScroller ring;
    CrowdAnimator crowd;
    TifoAnimator tifos;
    int goalTeamID;
    bool previousGoalScored;
    unsigned long goalStart_ms;
    unsigned long lastUpdate_ms;
    unsigned long lastTifo_ms;
};

#endif
