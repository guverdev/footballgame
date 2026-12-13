// See glbkit.hpp.

#include "glbkit.hpp"

#include <algorithm>
#include <fstream>
#include <sstream>

#include <boost/filesystem.hpp>
#include <SDL2/SDL_image.h>

#include "base/log.hpp"
#include "managers/resourcemanagerpool.hpp"
#include "utils/objectloader.hpp"

#include "../gamedefines.hpp"

namespace {
  const char *glbRoot = "media/objects/players/glb";
  std::vector<GlbBody*> bodies;
}

void GlbBodies::Load(boost::shared_ptr<Scene3D> scene3D) {
  Clear();
  if (!boost::filesystem::exists(glbRoot)) return;
  std::vector<std::string> names;
  for (boost::filesystem::directory_iterator it(glbRoot), end; it != end; ++it) {
    if (!boost::filesystem::is_directory(it->path())) continue;
    std::string name = it->path().filename().string();
    if (boost::filesystem::exists(std::string(glbRoot) + "/" + name + "/" + name + "_body.object")) names.push_back(name);
  }
  std::sort(names.begin(), names.end()); // same order on every machine
  ObjectLoader loader;
  for (unsigned int i = 0; i < names.size(); i++) {
    std::string dir = std::string(glbRoot) + "/" + names[i];
    GlbBody *body = new GlbBody();
    body->name = names[i];
    body->node = loader.LoadObject(scene3D, dir + "/" + names[i] + "_body.object");
    GetVertexColors(body->colorCoords, dir + "/" + names[i] + "_body.ase");
    std::ifstream kits((dir + "/kits.txt").c_str());
    std::string line;
    while (std::getline(kits, line)) {
      std::istringstream fields(line);
      std::string texture, mask;
      if (fields >> texture >> mask) {
        body->kitTextures.push_back(texture);
        body->kitMasks.push_back(mask);
      }
    }
    std::ifstream params((dir + "/" + names[i] + "_body.txt").c_str());
    std::string key;
    float value;
    while (params >> key >> value) {
      if (key == "trunk") body->trunkScale = value;
      else if (key == "upperarm") body->upperArmScale = value;
      else if (key == "width") body->shoulderWidthScale = value;
      else if (key == "height") body->heightFactor = value;
    }
    body->humanoidNode = loader.LoadObject(scene3D, "media/objects/players/player.object");
    body->humanoidNode->SetName("player");
    body->humanoidNode->SetLocalMode(e_LocalMode_Absolute);
    std::vector < boost::intrusive_ptr<Node> > joints;
    body->humanoidNode->GetNodes(joints, true);
    for (unsigned int j = 0; j < joints.size(); j++) {
      const std::string &joint = joints[j]->GetName();
      float k = 1.0f;
      if (joint == "neck" || joint == "left_shoulder" || joint == "right_shoulder") k = body->trunkScale;
      else if (joint == "left_elbow" || joint == "right_elbow") k = body->upperArmScale;
      Vector3 position = joints[j]->GetPosition() * k;
      // shoulders: the model's own width across, the trunk factor up and forward
      if (joint == "left_shoulder" || joint == "right_shoulder") position.coords[0] = joints[j]->GetPosition().coords[0] * body->shoulderWidthScale;
      if (k != 1.0f || !(position == joints[j]->GetPosition())) joints[j]->SetPosition(position, false);
    }
    body->humanoidNode->RecursiveUpdateSpatialData(e_SpatialDataType_Both);
    bodies.push_back(body);
    char info[160];
    snprintf(info, sizeof(info), "Player body %s (trunk %.3f, upper arm %.3f, width %.3f, height %.3f)", body->name.c_str(), body->trunkScale, body->upperArmScale, body->shoulderWidthScale, body->heightFactor);
    Log(e_Notice, "GlbBodies", "Load", info);
  }
}

GlbBody *GlbBodies::FindByTemplate(const Node *fullbodySourceNode) {
  for (unsigned int i = 0; i < bodies.size(); i++) if (bodies[i]->node.get() == fullbodySourceNode) return bodies[i];
  return 0;
}

void GlbBodies::Clear() {
  for (unsigned int i = 0; i < bodies.size(); i++) {
    if (bodies[i]->node) bodies[i]->node->Exit();
    if (bodies[i]->humanoidNode) bodies[i]->humanoidNode->Exit();
    delete bodies[i];
  }
  bodies.clear();
}

int GlbBodies::Count() {
  return bodies.size();
}

GlbBody *GlbBodies::Find(const std::string &name) {
  for (unsigned int i = 0; i < bodies.size(); i++) if (bodies[i]->name == name) return bodies[i];
  return 0;
}

GlbBody *GlbBodies::Pick(bool keeper, int playerID) {
  if (bodies.empty()) return 0;
  const char *forced = getenv("GF_GLB_BODY");
  if (forced && Find(forced)) return Find(forced);
  if (keeper && Find("keeper")) return Find("keeper");
  std::vector<GlbBody*> field;
  for (unsigned int i = 0; i < bodies.size(); i++) if (bodies[i]->name != "keeper") field.push_back(bodies[i]);
  if (field.empty()) return bodies[0];
  return field[(playerID < 0 ? -playerID : playerID) % field.size()];
}

// --- kits ---------------------------------------------------------------------

namespace {

  void Recolour(SDL_Surface *out, SDL_Surface *mask, const Vector3 &primary, const Vector3 &secondary) {
    SDL_LockSurface(out);
    SDL_LockSurface(mask);
    // reference brightness of each class, so the folds keep their shading
    double sum[2] = { 0, 0 };
    int count[2] = { 0, 0 };
    for (int pass = 0; pass < 2; pass++) {
      float ref[2];
      for (int i = 0; i < 2; i++) ref[i] = count[i] ? std::max(1.0, sum[i] / count[i]) : 255.0f;
      for (int y = 0; y < out->h; y++) {
        unsigned char *px = (unsigned char*)out->pixels + y * out->pitch;
        const unsigned char *mk = (const unsigned char*)mask->pixels + y * mask->pitch;
        for (int x = 0; x < out->w; x++) {
          int c = mk[x * 4];
          int cls = c > 228 ? 0 : (c > 175 ? 1 : -1);
          if (cls < 0) continue;
          float value = std::max(px[x * 4], std::max(px[x * 4 + 1], px[x * 4 + 2]));
          if (pass == 0) {
            sum[cls] += value;
            count[cls]++;
            continue;
          }
          // one design for the whole team: each body keeps its own model's stripes, sleeves and
          // panels in the mask, and painting them in two colours gave team mates different shirts
          const Vector3 &colour = primary;
          // only a part of the model's own shading, so a dark original and a light one end alike
          float shade = clamp(1.0f + (value / ref[cls] - 1.0f) * 0.4f, 0.78f, 1.10f);
          for (int ch = 0; ch < 3; ch++) px[x * 4 + ch] = (unsigned char)std::min(255.0f, colour.coords[ch] * shade);
        }
      }
    }
    SDL_UnlockSurface(mask);
    SDL_UnlockSurface(out);
  }

  std::string KitPrefix(GlbBody *body, const std::string &variant) {
    return "glbkit_" + body->name + "_" + variant + "__";
  }

}

boost::intrusive_ptr < Resource<Surface> > GlbKit(GlbBody *body, const std::string &variant, const Vector3 &primary, const Vector3 &secondary) {
  boost::intrusive_ptr < Resource<Surface> > first;
  if (!body) return first;
  auto surfaces = ResourceManagerPool::GetInstance().GetManager<Surface>(e_ResourceType_Surface);
  std::string dir = std::string(glbRoot) + "/" + body->name + "/";
  for (unsigned int k = 0; k < body->kitTextures.size(); k++) {
    std::string name = KitPrefix(body, variant) + body->kitTextures[k];
    bool exists = false;
    boost::intrusive_ptr < Resource<Surface> > kit = surfaces->FindExisting(name, exists);
    if (!exists) {
      bool alreadyThere = false;
      kit = surfaces->FetchCopy(dir + body->kitTextures[k], name, alreadyThere);
      SDL_Surface *maskLoaded = IMG_Load((dir + body->kitMasks[k]).c_str());
      if (maskLoaded) {
        SDL_Surface *mask = SDL_ConvertSurfaceFormat(maskLoaded, SDL_PIXELFORMAT_RGBA32, 0);
        SDL_FreeSurface(maskLoaded);
        kit->resourceMutex.lock();
        SDL_Surface *out = SDL_ConvertSurfaceFormat(kit->GetResource()->GetData(), SDL_PIXELFORMAT_RGBA32, 0);
        if (out && mask && out->w == mask->w && out->h == mask->h) {
          Recolour(out, mask, primary, secondary);
          // hackathon: the back of Baggio's shirt. The print comes ready in baggio_back.png (tools/italia_peru.py),
          // placed over the model's own print, which is first flattened to the shirt colour.
          if (variant.size() > 7 && variant.compare(variant.size() - 7, 7, "_baggio") == 0 && out->w == 1024 && out->h == 1024) {
            SDL_Surface *printLoaded = IMG_Load((dir + "baggio_back.png").c_str());
            if (printLoaded && body->kitTextures[k].find("kit1") != std::string::npos) {
              SDL_Surface *print = SDL_ConvertSurfaceFormat(printLoaded, SDL_PIXELFORMAT_RGBA32, 0);
              SDL_LockSurface(out);
              SDL_LockSurface(print);
              for (int y = 0; y < out->h && y < print->h; y++) {
                unsigned char *px = (unsigned char*)out->pixels + y * out->pitch;
                const unsigned char *pr = (const unsigned char*)print->pixels + y * print->pitch;
                const unsigned char *mk = (const unsigned char*)mask->pixels + y * mask->pitch;
                for (int x = 0; x < out->w && x < print->w; x++) {
                  bool backArea = x >= 600 && x < 940 && y >= 285 && y < 590; // the model's own number is outside the mask
                  // the model's sponsor, crest and maker prints (outside the mask) do not belong on this shirt
                  bool prints = (x >= 130 && x < 400 && y >= 370 && y < 590) || (x >= 650 && x < 900 && y >= 140 && y < 240);
                  if (backArea || prints) for (int ch = 0; ch < 3; ch++) px[x * 4 + ch] = (unsigned char)(primary.coords[ch] * 0.97f);
                  int alpha = pr[x * 4 + 3];
                  if (alpha) for (int ch = 0; ch < 3; ch++) px[x * 4 + ch] = (unsigned char)((pr[x * 4 + ch] * alpha + px[x * 4 + ch] * (255 - alpha)) / 255);
                }
              }
              SDL_UnlockSurface(print);
              SDL_UnlockSurface(out);
              SDL_FreeSurface(print);
            }
            if (printLoaded) SDL_FreeSurface(printLoaded);
          }
          kit->GetResource()->SetData(out);
        } else {
          Log(e_Warning, "GlbKit", "GlbKit", "Kit mask size differs: " + body->kitMasks[k]);
          if (out) SDL_FreeSurface(out);
        }
        kit->resourceMutex.unlock();
        if (mask) SDL_FreeSurface(mask);
      } else {
        Log(e_Warning, "GlbKit", "GlbKit", "No kit mask " + body->kitMasks[k]);
      }
    }
    if (!first) first = kit;
  }
  // a body without kit textures still needs a kit resource to pass around
  if (!first) first = surfaces->Fetch("media/textures/white.png");
  return first;
}

void GlbApplyKit(std::vector < MaterializedTriangleMesh > &meshes, boost::intrusive_ptr < Resource<Surface> > kit) {
  if (!kit) return;
  std::string ident = kit->GetIdentString();
  size_t cut = ident.find("__");
  if (ident.compare(0, 7, "glbkit_") != 0 || cut == std::string::npos) return;
  std::string prefix = ident.substr(0, cut + 2);
  auto surfaces = ResourceManagerPool::GetInstance().GetManager<Surface>(e_ResourceType_Surface);
  for (unsigned int i = 0; i < meshes.size(); i++) {
    if (!meshes[i].material.diffuseTexture) continue;
    bool found = false;
    boost::intrusive_ptr < Resource<Surface> > replacement = surfaces->FindExisting(prefix + meshes[i].material.diffuseTexture->GetIdentString(), found);
    if (found && replacement) {
      meshes[i].material.diffuseTexture = replacement;
      meshes[i].material.specular_amount = 0.01f;
      meshes[i].material.shininess = 0.01f;
    }
  }
}
