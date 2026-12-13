// Hackathon Ready Set Go: see hackathon.hpp

#include "hackathon.hpp"

#include <cmath>
#include <cstdio>
#include <cstdlib>
#include <ctime>
#include <fstream>
#include <sys/stat.h>

#include "match.hpp"
#include "ball.hpp"
#include "referee.hpp"
#include "team.hpp"
#include "player/player.hpp"
#include "../main.hpp"

#include "utils/gui2/widgets/image.hpp"
#include "utils/gui2/widgets/caption.hpp"
#include "managers/environmentmanager.hpp"
#include "managers/resourcemanagerpool.hpp"
#include "scene/objectfactory.hpp"
#include "scene/resources/soundbuffer.hpp"

// read by the postprocess shader and the screen recorder (opengl_renderer3d.cpp)
namespace blunted {
  extern float g_hackRain;
  extern float g_hackSepia;
  extern char g_hackRecordDir[512];
  extern volatile int g_hackRecordOn;
}

static const unsigned long baggioLength_ms = 7000;

// narration lines: file in media/sounds/narracion and its length
enum { V_Start, V_Goal1, V_Goal2, V_PenaltyGoal, V_Penalty, V_Baggio, V_Miss, V_Rain, V_Post, V_Final, V_StartShort, V_Count };
static const char *voiceFile[V_Count] = { "inicio", "gol1", "gol2", "golpenal", "penal", "baggio", "fallo", "lluvia", "palo", "final", "inicio_corto" };
static const unsigned long voiceLength_ms[V_Count] = { 15160, 3660, 2900, 6870, 8480, 3980, 2070, 3590, 3300, 7340, 2610 };

static std::string Fixed1(float v) {
  char b[32];
  snprintf(b, sizeof(b), "%.1f", v);
  return b;
}

HackathonShow::HackathonShow(Match *match) : match(match), state(0), taker(0), heldPlayer(0), frozenPlayer(0), kick_ms(0), goal_ms(0), baggioStart_ms(0),
    momentumSet(false), kickSpeed(0), penaltiesTaken(0), penaltiesScored(0), rain(0), rainAnnounced(false), lastSunDim(-1),
    recording(false), clipDone(false), clipReady_ms(0), radarHidden(false), showPenalty(false), showGoal(false), showStats(false), showBaggio(false), textsDirty(false),
    voiceNow(-1), voicePending(-1), voiceEnd_ms(0), lastPost_ms(0), speaking(false), startSaid(false), finalSaid(false), goalWas(false), goalsSaid(0) {

  scene3D = GetScene3D();
  for (int i = 0; i < V_Count; i++) {
    boost::intrusive_ptr < Resource<SoundBuffer> > buffer = ResourceManagerPool::GetInstance().GetManager<SoundBuffer>(e_ResourceType_SoundBuffer)->Fetch(
        std::string("media/sounds/narracion/") + voiceFile[i] + ".wav", true, true);
    voice[i] = boost::static_pointer_cast<Sound>(ObjectFactory::GetInstance().CreateObject(std::string("narracion_") + voiceFile[i], e_ObjectType_Sound));
    scene3D->CreateSystemObjects(voice[i]);
    voice[i]->SetSoundBuffer(buffer);
    voice[i]->SetLoop(false);
    scene3D->AddObject(voice[i]);
  }

  Gui2WindowManager *wm = GetMenuTask()->GetWindowManager();
  Gui2Root *root = wm->GetRoot();

  // positions and sizes in percent of the 5:4 menu area
  penaltyBanner = new Gui2Image(wm, "hack_penal", 20, 9, 60, 12);
  penaltyBanner->LoadImage("media/menu/hackathon/penal.png");
  goalBoard = new Gui2Image(wm, "hack_gol", 18, 9, 64, 16);
  goalBoard->LoadImage("media/menu/hackathon/gol_pjg.png");
  statsPanel = new Gui2Image(wm, "hack_benchips", 60, 30, 36, 36);
  statsPanel->LoadImage("media/menu/hackathon/benchips.png");
  clipBanner = new Gui2Image(wm, "hack_golbenchips", 22, 78, 56, 14);
#ifdef __EMSCRIPTEN__
  clipBanner->LoadImage("media/menu/hackathon/gol_benchips_web.png"); // the browser shows the replay, it records no file
#else
  clipBanner->LoadImage("media/menu/hackathon/gol_benchips.png");
#endif
  baggioBand = new Gui2Image(wm, "hack_1994", 0, 76, 100, 16);
  baggioBand->LoadImage("media/menu/hackathon/usa1994.png");
  Gui2Image *images[5] = { penaltyBanner, goalBoard, statsPanel, clipBanner, baggioBand };
  for (int i = 0; i < 5; i++) root->AddView(images[i]);

  // the score, on the lower strip of the goal board
  scoreCaption = new Gui2Caption(wm, "hack_score", 0, 0, 40, 4.6f, "");
  scoreCaption->SetColor(Vector3(255, 255, 255));
  scoreCaption->SetOutlineColor(Vector3(10, 16, 30));
  root->AddView(scoreCaption);
  // the five values of the Benchips panel, one per row drawn in the image
  for (int i = 0; i < 5; i++) {
    statCaptions[i] = new Gui2Caption(wm, "hack_stat" + int_to_str(i), 0, 0, 16, 2.6f, "");
    statCaptions[i]->SetColor(Vector3(255, 255, 255));
    statCaptions[i]->SetOutlineColor(Vector3(10, 16, 30));
    root->AddView(statCaptions[i]);
  }

  g_hackRain = 0.0f;
  g_hackSepia = 0.0f;
  g_hackRecordOn = 0;
}

HackathonShow::~HackathonShow() {
  for (int i = 0; i < V_Count; i++) {
    voice[i]->SetGain(0.0f);
    scene3D->DeleteObject(voice[i]);
    voice[i].reset();
  }
  g_hackRecordOn = 0;
  g_hackRain = 0.0f;
  g_hackSepia = 0.0f;
  Gui2View *views[11] = { penaltyBanner, goalBoard, statsPanel, clipBanner, baggioBand, scoreCaption,
                          statCaptions[0], statCaptions[1], statCaptions[2], statCaptions[3], statCaptions[4] };
  for (int i = 0; i < 11; i++) {
    views[i]->Exit();
    delete views[i];
  }
}

void HackathonShow::Play(int line) {
  unsigned long now = match->GetActualTime_ms();
  if (voiceNow >= 0 && now < voiceEnd_ms) voice[voiceNow]->SetGain(0.0f); // one voice at a time
  voice[line]->SetGain(2.4f * GetConfiguration()->GetReal("audio_volume", 0.5f));
  voice[line]->Poke(e_SystemType_Audio);
  voiceNow = line;
  voicePending = -1;
  voiceEnd_ms = now + voiceLength_ms[line] + 350;
  speaking = true;
}

// urgent lines cut what is being said; the others wait for their turn
void HackathonShow::Say(int line, bool urgent) {
  if (urgent || match->GetActualTime_ms() >= voiceEnd_ms) Play(line); else voicePending = line;
}

void HackathonShow::SayPost() {
  unsigned long now = match->GetActualTime_ms();
  if (state != 0 || (lastPost_ms != 0 && now - lastPost_ms < 12000)) return;
  lastPost_ms = now;
  Say(V_Post);
}

void HackathonShow::Process() {
  const HackathonScenario &scenario = GetHackathonScenario();
  unsigned long now = match->GetActualTime_ms();
  Ball *ball = match->GetBall();
  const RefereeBuffer &ref = match->GetRefereeBuffer();

  // --- weather: sun to rain, over 14 s --------------------------------------

  float target = 0.0f;
  if (scenario.rainAt_ms >= 0 && now >= (unsigned long)scenario.rainAt_ms) {
    target = clamp((now - scenario.rainAt_ms) / 14000.0f, 0.0f, 1.0f);
    if (!rainAnnounced) {
      rainAnnounced = true;
      Say(V_Rain);
      match->SpamMessage("empieza a llover", 4000);
    }
  }
  rain = target;
  g_hackRain = rain;
  float sunDim = 1.0f - 0.62f * rain;
  if (fabs(sunDim - lastSunDim) > 0.01f) {
    lastSunDim = sunDim;
    match->SetSunBrightness(sunDim);
  }

  // --- penalty --------------------------------------------------------------

  bool penaltyGiven = ref.active && ref.desiredSetPiece == e_SetPiece_Penalty;

  if (state == 0 && penaltyGiven) {
    state = 1;
    Say(V_Penalty, true);
    taker = 0;
    momentumSet = false;
    kickSpeed = 0;
    penaltiesTaken++;
  }

  if (state == 1) {
    if (penaltyGiven) {
      // the referee names the taker when the players are placed: until then his buffer still
      // holds the one of the previous set piece
      if (ref.taker && ref.taker != taker) {
        taker = ref.taker;
        printf("GFHACK penal: %s\n", taker->GetPlayerData()->GetLastName().c_str());
        fflush(stdout);
        if (scenario.sureGoal) frozenPlayer = match->GetTeam(abs(taker->GetTeam()->GetID() - 1))->GetGoalie();
      }
    } else if (taker) {
      // the taker has just touched the ball
      state = 2;
      kick_ms = now;
      kickPos = ball->Predict(0);
    } else {
      state = 0;
    }
  }

  if (state == 2) {
    float attack = -taker->GetTeam()->GetSide();
    if (!momentumSet) {
      momentumSet = true;
      // staged kicks: 1994 goes over the bar, the Benchips goal goes low to a corner
      if (scenario.baggio) {
        ball->SetMomentum(Vector3(attack * 23.5f, 1.1f, 10.6f));
      } else if (scenario.sureGoal) {
        ball->SetMomentum(Vector3(attack * 31.0f, 8.6f, 6.2f)); // 119 km/h, high to the corner
      }
    }
    if (frozenPlayer && now - kick_ms > 1200) frozenPlayer = 0;
    if (now - kick_ms <= 250) kickSpeed = std::max(kickSpeed, ball->GetMovement().GetLength());

    Vector3 ballPos = ball->Predict(0);
    if (match->IsGoalScored() && match->GetLastGoalTeamID() == taker->GetTeam()->GetID()) {
      state = 3;
      goal_ms = now;
      Say(V_PenaltyGoal, true);
      frozenPlayer = 0;
      match->messageCaptionRemoveTime_ms = now; // the goal board tells it; the match's own line would sit on top of it
      printf("GFHACK gol de penal\n");
      fflush(stdout);
      penaltiesScored++;
      clipDone = false;

      float seconds = (now - kick_ms) * 0.001f;
      float left = ballPos.coords[1] * attack; // seen by the taker
      std::string place = left > 1.2f ? "izquierda" : (left < -1.2f ? "derecha" : "centro");
      place += ballPos.coords[2] > 1.4f ? ", arriba" : ", abajo";
      statText[0] = taker->GetPlayerData()->GetLastName();
      statText[1] = int_to_str((int)round(kickSpeed * 3.6f)) + " km/h";
      statText[2] = place;
      statText[3] = Fixed1(seconds) + " s";
      statText[4] = int_to_str(penaltiesScored) + " / " + int_to_str(penaltiesTaken);
      scoreText = match->GetMatchData()->GetTeamData(0)->GetShortName() + "  " + int_to_str(match->GetMatchData()->GetGoalCount(0)) + " - " +
                  int_to_str(match->GetMatchData()->GetGoalCount(1)) + "  " + match->GetMatchData()->GetTeamData(1)->GetShortName();
      textsDirty = true;
    } else if (fabs(ballPos.coords[0]) > pitchHalfW + 0.6f || now - kick_ms > 3500) {
      // saved, wide or over
      frozenPlayer = 0;
      printf("GFHACK penal sin gol (x %.1f y %.1f z %.1f)\n", ballPos.coords[0], ballPos.coords[1], ballPos.coords[2]);
      fflush(stdout);
      if (scenario.baggio) {
        state = 4;
        baggioStart_ms = now;
        heldPlayer = taker;
        Say(V_Baggio, true);
      } else {
        state = 0;
        Say(V_Miss, true);
      }
    }
  }

  if (state == 4 && now - baggioStart_ms > baggioLength_ms) {
    state = 0;
    baggioStart_ms = 0;
    heldPlayer = 0;
  }

  // --- narration ------------------------------------------------------------

  if (!startSaid && now > 1200) {
    startSaid = true;
    // a staged criterion comes within seconds: only the short opening fits before it
    bool staged = scenario.penaltyAt_ms >= 0 || (scenario.rainAt_ms >= 0 && scenario.rainAt_ms < 30000);
    Say(staged ? V_StartShort : V_Start);
  }
  bool goalIs = match->IsGoalScored();
  if (goalIs && !goalWas && state != 3) Say((goalsSaid++ % 2 == 0) ? V_Goal1 : V_Goal2, true);
  goalWas = goalIs;
  if (!finalSaid && match->IsGameOver()) {
    finalSaid = true;
    Say(V_Final, true);
  }
  if (now >= voiceEnd_ms) {
    speaking = false;
    if (voicePending >= 0) Play(voicePending);
  }

  unsigned long sinceGoal = state == 3 ? now - goal_ms : 0;
  showPenalty = state == 1 || (state == 2 && now - kick_ms < 900);
  showGoal = state == 3 && sinceGoal > 500;
  showStats = state == 3 && sinceGoal > 2200;
  showBaggio = state == 4 && now - baggioStart_ms > 500;

  float sepia = 0.0f;
  if (state == 4) {
    unsigned long t = now - baggioStart_ms;
    sepia = clamp(t / 600.0f, 0.0f, 1.0f) * clamp((baggioLength_ms - t) / 500.0f, 0.0f, 1.0f);
  }
  g_hackSepia = sepia;
}

void HackathonShow::ShowOnly(Gui2Image *image, bool show) {
  if (show && !image->IsVisible()) image->Show();
  if (!show && image->IsVisible()) image->Hide();
}

void HackathonShow::Put() {
  bool paused = match->GetPause();

  // the replay of a penalty goal is the "Gol Benchips" clip
  if (state == 3 && paused && !recording && !clipDone) {
#ifdef __EMSCRIPTEN__
    recording = true;  // the banner over the replay; no frames are written in the browser
  }
  if (false) {
#endif
    time_t stamp = time(0);
    char name[64];
    strftime(name, sizeof(name), "%Y%m%d-%H%M%S", localtime(&stamp));
    const char *home = getenv("HOME");
    std::string base = home ? std::string(home) + "/Movies/GolBenchips" : std::string("GolBenchips");
    mkdir(base.c_str(), 0755);
    clipDir = base + "/" + name;
    mkdir(clipDir.c_str(), 0755);
    snprintf(g_hackRecordDir, sizeof(g_hackRecordDir), "%s", clipDir.c_str());
    g_hackRecordOn = 1;
    recording = true;
  }
  if (recording && !paused) FinishClip();

  // cinematic shots (the penalty, the cuts after a goal, the replay, the 1994 moment) go without
  // the radar: it sits over the picture, and where the 1994 band and the clip banner go
  bool noRadar = showBaggio || recording || state != 0 || paused || match->IsGoalScored();
  if (match->radar) {
    if (noRadar && !radarHidden) match->radar->Hide();
    if (!noRadar && radarHidden) match->radar->Show();
    radarHidden = noRadar;
  }

  ShowOnly(penaltyBanner, showPenalty && !paused);
  ShowOnly(baggioBand, showBaggio && !paused);
  ShowOnly(goalBoard, showGoal);
  ShowOnly(statsPanel, showStats);
  ShowOnly(clipBanner, recording);

  if (textsDirty) {
    textsDirty = false;
    scoreCaption->SetCaption(scoreText);
    for (int i = 0; i < 5; i++) statCaptions[i]->SetCaption(statText[i]);
  }
  if (showGoal) {
    scoreCaption->SetPosition(50 - scoreCaption->GetTextWidthPercent() * 0.5f, 19.2f);
    if (!scoreCaption->IsVisible()) scoreCaption->Show();
  } else if (scoreCaption->IsVisible()) scoreCaption->Hide();
  for (int i = 0; i < 5; i++) {
    if (showStats) {
      // right-aligned inside the panel (x 60..96 %), rows drawn at these heights in the image
      statCaptions[i]->SetPosition(94.0f - statCaptions[i]->GetTextWidthPercent(), 41.0f + i * 4.85f);
      if (!statCaptions[i]->IsVisible()) statCaptions[i]->Show();
    } else if (statCaptions[i]->IsVisible()) statCaptions[i]->Hide();
  }

  // back to the match after the replay: the goal is told, the clip is on disk
  if (state == 3 && !paused && clipDone && match->GetActualTime_ms() - goal_ms > 6500) {
    state = 0;
    showGoal = showStats = false;
  }
}

void HackathonShow::FinishClip() {
  g_hackRecordOn = 0;
  recording = false;
  clipDone = true;
#ifdef __EMSCRIPTEN__
  return;
#endif

  std::ofstream text((clipDir + "/compartir.txt").c_str());
  text << "\xE2\x9A\xBD \xC2\xA1GOL BENCHIPS! \xE2\x9A\xBD\n\n";
  text << statText[0] << " lo clav\xC3\xB3 de penal: " << statText[1] << ", " << statText[2] << ", en " << statText[3] << ".\n";
  text << scoreText << "\n\n";
  text << "Hecho en la Hackathon Ready Set Go! de JMD Learning, con Pragmatic, Holistec, PJG System y Benchips.\n";
  text << "#GolBenchips #HackathonJMD #ReadySetGo\n\n";
  text << "\xF0\x9F\x93\x9A Aprende aqu\xC3\xAD: https://jmd-learn.online\n";
  text.close();

  // frames -> gol_benchips.mp4 in the background; the frames go away when the video exists
  // (started from the Finder the game has no Homebrew in its PATH)
  std::string cmd = "(cd '" + clipDir + "' && FF=$(command -v ffmpeg || ls /opt/homebrew/bin/ffmpeg /usr/local/bin/ffmpeg 2>/dev/null | head -1) "
                    "&& \"$FF\" -y -loglevel error -framerate 20 -i f_%05d.bmp "
                    "-vf 'scale=trunc(iw/2)*2:trunc(ih/2)*2' -c:v libx264 -pix_fmt yuv420p -movflags +faststart gol_benchips.mp4 "
                    "&& rm -f f_*.bmp) > /dev/null 2>&1 &";
  if (::system(cmd.c_str()) != 0) printf("hackathon: ffmpeg could not start, the frames stay in %s\n", clipDir.c_str());
  printf("GFCLIP %s\n", clipDir.c_str());
  fflush(stdout);
  match->SpamMessage("gol benchips guardado en movies/golbenchips", 5000);
}

// USA 1994: first the taker from the front, low, with the pitch behind him; then from
// behind, with the goal he missed.
bool HackathonShow::UpdateCamera() {
  if (state != 4 || !heldPlayer) return false;
  unsigned long t = match->GetActualTime_ms() - baggioStart_ms;
  if (t < 500) return false; // the broadcast camera follows the ball over the bar first
  float attack = -heldPlayer->GetTeam()->GetSide();
  Vector3 pos = heldPlayer->GetPosition().Get2D();
  Vector3 toGoal = (Vector3(pitchHalfW * attack, 0, 0) - pos).GetNormalized(Vector3(attack, 0, 0));
  Vector3 side(-toGoal.coords[1], toGoal.coords[0], 0);
  if (t < 4200) {
    float p = (t - 500) / 3700.0f;
    match->SetLookAtCamera(pos + toGoal * (5.6f - 1.6f * p) + side * 0.9f + Vector3(0, 0, 1.15f), pos + Vector3(0, 0, 1.5f), 26.0f);
  } else {
    float p = (t - 4200) / (float)(baggioLength_ms - 4200);
    match->SetLookAtCamera(pos - toGoal * (7.5f + 1.5f * p) - side * 2.2f + Vector3(0, 0, 2.3f), pos + toGoal * 6.0f + Vector3(0, 0, 1.4f), 34.0f);
  }
  return true;
}
