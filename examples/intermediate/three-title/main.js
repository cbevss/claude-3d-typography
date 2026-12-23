// An extruded title (TextGeometry, kerned) with a signed-distance-field caption (troika-three-text).
import * as THREE from 'three';
import {FontLoader} from 'three/addons/loaders/FontLoader.js';
import {RoomEnvironment} from 'three/addons/environments/RoomEnvironment.js';
import {Text} from 'troika-three-text';
import {kernedText, layoutLine} from '../../../templates/three/kerned-text.js';

const WIDTH = 960;
const HEIGHT = 540;

async function main() {
  const renderer = new THREE.WebGLRenderer({antialias: true, preserveDrawingBuffer: true});
  renderer.setSize(WIDTH, HEIGHT, false);
  renderer.toneMapping = THREE.NeutralToneMapping;
  document.body.appendChild(renderer.domElement);

  const scene = new THREE.Scene();
  scene.background = new THREE.Color('#101318');
  const pmrem = new THREE.PMREMGenerator(renderer);
  scene.environment = pmrem.fromScene(new RoomEnvironment(), 0.04).texture;
  scene.environmentIntensity = 0.35;
  const key = new THREE.DirectionalLight('#fff4e6', 2.2);
  key.position.set(-3, 4, 5);
  scene.add(key);

  const font = await new FontLoader().loadAsync('inter-bold.typeface.json');
  const face = new THREE.MeshStandardMaterial({color: '#f2efe8', roughness: 0.5});
  const side = new THREE.MeshStandardMaterial({color: '#e0603a', roughness: 0.45});
  const capHeight = 1;
  const size = (capHeight * font.data.resolution) / font.data.capHeight;
  const title = kernedText('WAVEFORM', font, {size, depth: 0.22, bevel: 0.008, tracking: 30, materials: [face, side]});
  title.position.y = 0.25;
  scene.add(title);

  const caption = new Text();
  caption.text = 'Extruded title, distance-field caption';
  caption.font = 'inter-light.ttf';        // without this troika fetches a default font from a CDN
  caption.fontSize = 0.34;                 // em height in scene units
  caption.anchorX = 'center';
  caption.anchorY = 'top';
  caption.sdfGlyphSize = 64;
  caption.color = '#c9d2e0';
  caption.position.set(0, -0.5, 0);
  scene.add(caption);
  await new Promise((resolve) => caption.sync(resolve));   // layout and SDF atlas are asynchronous

  const box = new THREE.Box3().setFromObject(title);
  const camera = new THREE.PerspectiveCamera(20, WIDTH / HEIGHT, 0.1, 200);
  const visibleWidth = (box.max.x - box.min.x) / 0.82;
  const distance = visibleWidth / (2 * Math.tan(THREE.MathUtils.degToRad(camera.fov) / 2) * camera.aspect);
  const yaw = THREE.MathUtils.degToRad(16);
  camera.position.set(Math.sin(yaw) * distance, distance * 0.06, Math.cos(yaw) * distance);
  camera.lookAt(0, 0, 0);
  renderer.render(scene, camera);

  window.__result = {
    letters: title.children.length,
    groups: title.children[0].geometry.groups.map((g) => g.materialIndex),
    titleWidth: +(box.max.x - box.min.x).toFixed(4),
    depth: +(box.max.z - box.min.z).toFixed(4),
    triangles: renderer.info.render.triangles,
    captionGlyphs: caption.textRenderInfo.glyphAtlasIndices.length,
    pens: layoutLine('WAVEFORM', font.data, font.data.resolution, {tracking: 0}).letters.map((l) => l.x),
    revision: THREE.REVISION,
  };
}

main().catch((error) => { window.__result = {error: String(error && error.stack || error)}; });
