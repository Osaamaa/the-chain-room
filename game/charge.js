// The lightning lines and the eyes of the electric monster shine by themselves, as strongly as he is charged. No picture of its own
// is needed for that: scripts/67 paints only them in a full blue, so the colour of the skin says what shines.
import * as THREE from "three";

const LINES = new THREE.Color(0.3, 0.72, 1);
const SKIN = 1.7; // his skin is nearly black: that much more light, or nobody sees his muscles

// After creature.js has given him his materials. Returns the switch: 0 = dark, 1 = full
export function lightLines(creature) {
  const charge = { value: new THREE.Color(0, 0, 0) };
  creature.body.traverse(({ isSkinnedMesh, material }) => {
    if (!isSkinnedMesh) return;
    material.color.setScalar(SKIN);
    const glow = material.onBeforeCompile; // the light of a change
    material.onBeforeCompile = (shader, renderer) => {
      glow(shader, renderer);
      shader.uniforms.charge = charge;
      shader.fragmentShader = shader.fragmentShader
        .replace("void main() {", "uniform vec3 charge;\nvoid main() {")
        .replace("#include <map_fragment>", `#include <map_fragment>
float blue = sampledDiffuseColor.b, line = smoothstep(0.5, 0.8, (blue - sampledDiffuseColor.r) / (blue + 0.02)) * smoothstep(0.08, 0.35, blue);`)
        .replace("#include <tonemapping_fragment>", `#include <tonemapping_fragment>
gl_FragColor.rgb = mix(gl_FragColor.rgb, charge, line); // after the camera, which would turn it grey`);
    };
    material.customProgramCacheKey = () => "charged";
  });
  return (much) => charge.value.copy(LINES).multiplyScalar(0.05 + 1.15 * much);
}
