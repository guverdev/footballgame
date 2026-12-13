#version 150

#pragma optimize(on)

uniform sampler2D map_accumulation; // 0
uniform sampler2D map_modifier;     // 1
uniform sampler2D map_depth;        // 2

uniform float contextWidth;
uniform float contextHeight;
uniform float contextX;
uniform float contextY;

uniform vec2 cameraClip;

uniform float fogScale;

// hackathon: 0 = sunny .. 1 = raining; seconds for the streaks; 0..1 the 1994 grade
uniform float rain;
uniform float rainTime;
uniform float sepia;

float Hash(vec2 p) {
  return fract(sin(dot(p, vec2(127.1, 311.7))) * 43758.5453);
}

// one layer of slanted streaks: thin columns, each with drops falling at its own speed
float RainLayer(vec2 uv, float columns, float speed, float length) {
  uv.x += uv.y * 0.16;
  float column = floor(uv.x * columns);
  float inColumn = fract(uv.x * columns);
  float seed = Hash(vec2(column, columns));
  float fall = fract(uv.y * (2.0 + seed * 2.0) + rainTime * speed * (0.8 + seed * 0.5) + seed * 7.0);
  float drop = smoothstep(1.0 - length, 1.0, fall);
  float thin = smoothstep(0.42, 0.5, inColumn) * (1.0 - smoothstep(0.5, 0.58, inColumn));
  return drop * thin * step(0.45, seed);
}

out vec4 stdout;

// http://mouaif.wordpress.com/2009/01/05/photoshop-math-with-glsl-shaders/

#define GammaCorrection(color, gamma) pow(color, 1.0 / gamma)

// For all settings: 1.0 = 100% 0.5=50% 1.5 = 150%
vec3 ContrastSaturationBrightness(vec3 color, float brt, float con, float sat) {
  const vec3 LumCoeff = vec3(0.2125, 0.7154, 0.0721);
  // Increase or decrease these values to adjust r, g and b color channels seperately
  vec3 AvgLumin = vec3(0.5, 0.5, 0.5);
  vec3 brtColor = color * brt;
  vec3 intensity = vec3(dot(brtColor, LumCoeff));
  vec3 satColor = mix(intensity, brtColor, sat);
  vec3 conColor = mix(AvgLumin, satColor, con);

  return conColor;
}

vec3 AlternateContrast(vec3 color, float bias) {
  return color * (1.0f - bias) + (-cos(clamp(color, 0.0f, 1.0f) * 3.14159265f) * 0.5f + 0.5f) * bias;
}

vec3 Compress(vec3 color, float startThreshold, float endThreshold) {
  float range = endThreshold - startThreshold;
  float compressedRange = 1.0f - startThreshold;
  for (int c = 0; c < 3; c++) {
    if (color[c] > startThreshold) {
      color[c] = (color[c] - startThreshold) / range; // 0 to 1
      color[c] = pow(color[c], 0.5f);
      color[c] = startThreshold + color[c] * compressedRange;
    }
  }
  return color;
}


void main(void) {
  vec2 texCoord = gl_FragCoord.xy;
  texCoord.x -= contextX;
  texCoord.y -= contextY;
  texCoord.x /= contextWidth;
  texCoord.y /= contextHeight;

  vec4 accum = texture(map_accumulation, texCoord);
  vec3 base = accum.rgb;

  vec4 modifier = texture(map_modifier, texCoord);

  // edge blur
  if (modifier.r > 0.0) {
    vec3 smoothPixel = vec3(0);
    smoothPixel += texture(map_accumulation, texCoord + vec2(0.0, 1.0 / contextHeight)).xyz;
    smoothPixel += texture(map_accumulation, texCoord + vec2(1.0 / contextWidth, 0.0)).xyz;
    smoothPixel += texture(map_accumulation, texCoord + vec2(0.0, -1.0 / contextHeight)).xyz;
    smoothPixel += texture(map_accumulation, texCoord + vec2(-1.0 / contextWidth, 0.0)).xyz;
    smoothPixel *= 0.25;
    base = base * (1.0 - modifier.r) + smoothPixel * modifier.r;
    //base = base * (1.0 - modifier.r) + vec3(0, 0, 0) * modifier.r * 0.5 + smoothPixel * modifier.r * 0.5; // cartooney effect
    //base = base * (1.0 - modifier.r) + vec3(0, 0, 0) * modifier.r * 0.8 + smoothPixel * modifier.r * 0.2; // cartooney effect
  }


  // SSAO blur

  int SSAO_blurSize = 4;

  float SSAO = 0.0f; // texture(map_modifier, texCoord).g;

  vec2 texelSize = 1.0f / vec2(textureSize(map_modifier, 0));
  vec2 hlim = vec2(float(-SSAO_blurSize) * 0.5f + 0.5f);
  for (int x = 0; x < SSAO_blurSize; ++x) {
    for (int y = 0; y < SSAO_blurSize; ++y) {
      vec2 offset = (hlim + vec2(float(x), float(y))) * texelSize;
      SSAO += texture(map_modifier, texCoord + offset).g;
    }
  }
  SSAO = SSAO / float(SSAO_blurSize * SSAO_blurSize);
  //SSAO = clamp(SSAO * 3.0f - 2.0f, 0.0f, 1.0f);

  //vec3 fragColor = vec3(SSAO);
  vec3 fragColor = base * SSAO;


  // fog

  float depth = texture(map_depth, texCoord).x;

  // convert from non-linear to linear
  float fragDepth = cameraClip.y / (depth - cameraClip.x);

//  vec3 fogColor = vec3(0.84, 0.98, 1.0);
//  vec3 fogColor = vec3(1.0, 0.9, 0.86);
//  vec3 fogColor = vec3(0.85, 0.65, 1.0);
  // Football Lab look: thinner, bluish haze and a sky gradient instead of a flat grey fill
  vec3 fogColor = mix(vec3(0.74, 0.81, 0.90), vec3(0.50, 0.54, 0.58), rain);

  // rain: the haze closes in
  float fogFactor = clamp(fragDepth * 0.01f * (1.0f - fogScale) * (1.0f + rain * 0.5f) - 0.16f * fogScale * (1.0f - rain * 0.5f), 0.0f, 0.12f + rain * 0.10f);

  fragColor = fragColor * (1.0f - fogFactor) + fogColor * fogFactor;
  if (depth > 0.999f) {
    float skyT = clamp((texCoord.y - 0.35f) * 1.8f, 0.0f, 1.0f);
    vec3 clearSky = mix(vec3(0.80, 0.86, 0.92), vec3(0.36, 0.54, 0.80), skyT);
    vec3 stormSky = mix(vec3(0.52, 0.55, 0.59), vec3(0.27, 0.30, 0.35), skyT);
    fragColor = mix(clearSky, stormSky, rain);
  }

  float brightness = 1.0f - rain * 0.24f;
  float contrastBias = 0.3f;//0.1f; // 0 == normal .. 1 == 'fake hdri'
  float saturation = 1.05f * (0.4f + SSAO * 0.6f) * (1.0f - rain * 0.38f); // SSAO shadows are less saturated

  // now happens automagically because of glEnable(GL_FRAMEBUFFER_SRGB)
/*
  fragColor.r = GammaCorrection(fragColor.r, gamma);
  fragColor.g = GammaCorrection(fragColor.g, gamma);
  fragColor.b = GammaCorrection(fragColor.b, gamma);
*/

  fragColor = ContrastSaturationBrightness(fragColor, brightness, 1.0f, saturation);
  fragColor = AlternateContrast(fragColor, contrastBias);
  fragColor = clamp(fragColor, 0.0, 1.0);

  // rain streaks, two depths
  if (rain > 0.01f) {
    vec2 uv = vec2(texCoord.x * contextWidth / contextHeight, texCoord.y);
    float streaks = RainLayer(uv, 170.0f, 2.6f, 0.12f) * 0.6f + RainLayer(uv + vec2(0.37f, 0.11f), 95.0f, 2.0f, 0.18f) * 0.9f + RainLayer(uv + vec2(0.71f, 0.53f), 48.0f, 1.6f, 0.22f);
    fragColor += vec3(0.82, 0.87, 0.94) * streaks * rain * 0.50f;
    fragColor = clamp(fragColor, 0.0, 1.0);
  }

  // USA 1994: old film, dark corners
  if (sepia > 0.01f) {
    float lum = dot(fragColor, vec3(0.2125, 0.7154, 0.0721));
    vec3 old = vec3(lum * 1.08f, lum * 0.94f, lum * 0.74f);
    vec2 fromCentre = texCoord - vec2(0.5f);
    float vignette = 1.0f - dot(fromCentre, fromCentre) * 1.5f;
    fragColor = mix(fragColor, old * vignette, sepia * 0.88f);
  }

#ifdef GF_WEBGL
  // the browser's canvas is not an sRGB framebuffer: encode here what GL_FRAMEBUFFER_SRGB does
  fragColor = pow(fragColor, vec3(1.0 / 2.2));
#endif

  //gl_FragColor = vec4(fragColor, 0);
  //fragColor = vec3(0, 0.5, 1.0);
  stdout = vec4(fragColor, 0);
}
