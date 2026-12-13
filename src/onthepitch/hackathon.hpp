// Hackathon Ready Set Go (13-12-2026): the surprise criteria, staged inside the match.
//  - sun to rain during the match (light, haze, sky and streaks in the postprocess shader)
//  - the penalty is presented by Pragmatic and Holistec (banner + LED boards)
//  - a penalty goal: scoreboard with PJG System, Benchips panel with the stats of the kick,
//    and the replay recorded as the "Gol Benchips" clip with a short text to share
//  - USA 1994: the taker sends it over the bar and stays standing, head down

#ifndef _HPP_HACKATHON
#define _HPP_HACKATHON

#include <string>

#include "../gamedefines.hpp"
#include "base/math/vector3.hpp"
#include "scene/scene3d/scene3d.hpp"
#include "scene/objects/sound.hpp"

using namespace blunted;

class Match;
class Player;
namespace blunted {
  class Gui2Image;
  class Gui2Caption;
}

class HackathonShow {

  public:
    HackathonShow(Match *match);
    ~HackathonShow();

    void Process();        // every 10 ms of match time
    void Put();            // every drawn frame, also while the replay runs
    bool UpdateCamera();   // true when it placed the camera (the 1994 moment)

    Player *GetHeldPlayer() const { return heldPlayer; }   // stands still, head down
    Player *GetFrozenPlayer() const { return frozenPlayer; } // the keeper of the staged goal: he does not dive
    bool HoldRestart() const { return baggioStart_ms != 0; }
    bool PenaltyLeds() const { return state == 1 || state == 2; }
    bool PenaltyKicked() const { return state == 2 || state == 4; }
    float CrowdDuck() const { return speaking ? 0.4f : 1.0f; } // the crowd steps back while the narrator talks
    void SayPost();        // the ball hit the woodwork

  protected:
    void ShowOnly(Gui2Image *image, bool show);
    void FinishClip();
    void Say(int line, bool urgent = false);
    void Play(int line);

    Match *match;

    // 0 nothing, 1 penalty given, 2 ball kicked, 3 goal, 4 the 1994 moment
    int state;
    Player *taker;
    Player *heldPlayer;
    Player *frozenPlayer;
    unsigned long kick_ms;
    unsigned long goal_ms;
    unsigned long baggioStart_ms;
    bool momentumSet;
    float kickSpeed;
    Vector3 kickPos;
    int penaltiesTaken;
    int penaltiesScored;

    // weather
    float rain;
    bool rainAnnounced;
    float lastSunDim;

    // clip
    bool recording;
    bool clipDone;
    std::string clipDir;
    unsigned long clipReady_ms;

    // widgets
    Gui2Image *penaltyBanner;
    Gui2Image *goalBoard;
    Gui2Image *statsPanel;
    Gui2Image *clipBanner;
    Gui2Image *baggioBand;
    Gui2Caption *scoreCaption;
    Gui2Caption *statCaptions[5];

    // what Put() must show (written by Process)
    bool showPenalty, showGoal, showStats, showBaggio;
    std::string scoreText;
    std::string statText[5];
    bool textsDirty;
    bool radarHidden;

    // narration: Guver's own voice, cut from his recording (tools/narracion/armar.sh)
    boost::shared_ptr<Scene3D> scene3D;
    boost::intrusive_ptr<Sound> voice[11];
    int voiceNow;
    int voicePending;
    unsigned long voiceEnd_ms;
    unsigned long lastPost_ms;
    bool speaking;
    bool startSaid;
    bool finalSaid;
    bool goalWas;
    int goalsSaid;
};

#endif
