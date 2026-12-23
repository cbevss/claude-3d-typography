// One mesh per letter from a typeface JSON made by scripts/font_to_typeface.py, with the font's kerning.
// FontLoader ignores kerning, so each glyph is built alone and placed by hand.
import {Group, Mesh} from 'three';
import {TextGeometry} from 'three/addons/geometries/TextGeometry.js';
import {toCreasedNormals} from 'three/addons/utils/BufferGeometryUtils.js';

/** Pen positions in scene units. tracking is in thousandths of an em; size is the em size. */
export function layoutLine(text, data, size, {tracking = 0, kerning = true} = {}) {
  const scale = size / data.resolution;
  const letters = [];
  let pen = 0;
  let previous = null;
  for (const char of text) {
    const glyph = data.glyphs[char];
    if (!glyph) throw new Error(`typeface has no glyph for ${JSON.stringify(char)}; convert the font again`);
    if (previous !== null) {
      pen += (tracking / 1000) * size;
      if (kerning) pen += (data.kerning?.[previous + char] ?? 0) * scale;
    }
    if (char.trim()) letters.push({char, x: pen, left: pen + glyph.x_min * scale, right: pen + glyph.x_max * scale});
    pen += glyph.ha * scale;
    previous = char;
  }
  return {letters, advance: pen};
}

/**
 * A Group centred on its ink: x on the outline extent, y on half the cap height (not on the
 * bounding box, so words with and without descenders share a baseline), z on the middle of the depth.
 * materials = [capMaterial, sideAndBevelMaterial]; each letter's pivot is its own centre line.
 */
export function kernedText(text, font, {size = 1, depth = 0.2, bevel = 0, keepWeight = false, curveSegments = 8,
  bevelSegments = 3, tracking = 0, kerning = true, materials} = {}) {
  const data = font.data;
  if (2 * bevel > depth) throw new Error('bevel is more than half the total depth');
  const line = layoutLine(text, data, size, {tracking, kerning});
  if (!line.letters.length) throw new Error('nothing to build: the text has no visible characters');
  const group = new Group();
  const centreX = (Math.min(...line.letters.map((l) => l.left)) + Math.max(...line.letters.map((l) => l.right))) / 2;
  const capHeight = (data.capHeight ?? data.resolution * 0.7) * (size / data.resolution);
  for (const letter of line.letters) {
    let geometry = new TextGeometry(letter.char, {
      font, size, curveSegments,
      depth: depth - 2 * bevel,          // TextGeometry adds bevelThickness at both ends
      bevelEnabled: bevel > 0,
      bevelThickness: bevel,
      bevelSize: bevel,
      bevelOffset: keepWeight ? -bevel : 0,
      bevelSegments,
    });
    geometry = toCreasedNormals(geometry, Math.PI / 5);  // smooth curves, crisp edges; groups survive
    const middle = (letter.left + letter.right) / 2 - letter.x;
    geometry.translate(-middle, -capHeight / 2, -(depth / 2 - bevel));
    const mesh = new Mesh(geometry, materials);
    mesh.position.x = letter.x + middle - centreX;
    mesh.userData = {char: letter.char};
    group.add(mesh);
  }
  group.userData = {capHeight, width: line.advance};
  return group;
}
