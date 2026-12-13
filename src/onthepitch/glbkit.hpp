// Player bodies converted from GLB files (tools/glb2gf.py), one folder each
// under media/objects/players/glb/, and their team kits: copies of the body
// textures with shirt, shorts and socks recoloured through the kit masks.

#ifndef _HPP_GLBKIT
#define _HPP_GLBKIT

#include <map>
#include <string>
#include <vector>

#include "types/resource.hpp"
#include "scene/resources/surface.hpp"
#include "scene/scene3d/scene3d.hpp"
#include "scene/scene3d/node.hpp"
#include "scene/resources/geometrydata.hpp"
#include "base/math/vector3.hpp"

using namespace blunted;

struct GlbBody {
  std::string name;                       // folder name, e.g. "outfield"
  boost::intrusive_ptr<Node> node;        // template the humanoids copy
  std::map<Vector3, Vector3> colorCoords; // bone weights by vertex position
  std::vector<std::string> kitTextures;   // texture file names the kits replace
  std::vector<std::string> kitMasks;      // their masks, same order
  // the body's own skeleton: player.object with the trunk and upper arms
  // scaled to the model's proportions (<name>_body.txt from tools/glb2gf.py)
  boost::intrusive_ptr<Node> humanoidNode;
  float trunkScale = 1.0f;
  float upperArmScale = 1.0f;
  float shoulderWidthScale = 1.0f;
  float heightFactor = 1.0f;              // multiplies the player's height multiplier
};

namespace GlbBodies {
  // Loads every media/objects/players/glb/<name>/<name>_body.object.
  void Load(boost::shared_ptr<Scene3D> scene3D);
  void Clear();
  int Count();
  // Keepers get the body named "keeper" when there is one. Outfield players
  // spread over the other bodies by player id. GF_GLB_BODY=<name> forces one.
  GlbBody *Pick(bool keeper, int playerID);
  GlbBody *Find(const std::string &name);
  // The body whose template node is fullbodySourceNode, or 0.
  GlbBody *FindByTemplate(const Node *fullbodySourceNode);
}

// Recoloured copies of every kit texture of the body. primary/secondary:
// kit colours 0..255; variant: unique per kit (e.g. "t0_field"). Returns one
// of the copies; its ident tells GlbApplyKit which set to use.
boost::intrusive_ptr < Resource<Surface> > GlbKit(GlbBody *body, const std::string &variant, const Vector3 &primary, const Vector3 &secondary);

// Swaps the kit textures of a humanoid's body geometry for the set the kit
// resource belongs to (from GlbKit).
void GlbApplyKit(std::vector < MaterializedTriangleMesh > &meshes, boost::intrusive_ptr < Resource<Surface> > kit);

#endif
