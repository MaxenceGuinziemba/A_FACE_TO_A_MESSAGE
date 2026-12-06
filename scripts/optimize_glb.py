"""Optimize a GLB model by compressing textures to JPEG and resizing.

Usage: python scripts/optimize_glb.py input.glb output.glb [max_size]
  max_size: max texture dimension (default 512)
"""

import sys
import io
from pathlib import Path
from PIL import Image
from pygltflib import GLTF2

def optimize_glb(input_path, output_path, max_size=512, jpeg_quality=80):
    g = GLTF2.load(str(input_path))
    buf = g.binary_blob()

    new_blobs = []
    offset = 0

    for i, bv in enumerate(g.bufferViews):
        blob = buf[bv.byteOffset:bv.byteOffset + bv.byteLength]

        is_image = any(
            img.bufferView == i for img in g.images
        )

        if is_image:
            img_obj = next(img for img in g.images if img.bufferView == i)
            try:
                pil_img = Image.open(io.BytesIO(blob))
                w, h = pil_img.size
                if max(w, h) > max_size:
                    ratio = max_size / max(w, h)
                    new_w, new_h = int(w * ratio), int(h * ratio)
                    pil_img = pil_img.resize((new_w, new_h), Image.LANCZOS)

                out = io.BytesIO()
                if pil_img.mode == 'RGBA':
                    pil_img.save(out, format='PNG', optimize=True)
                    img_obj.mimeType = 'image/png'
                else:
                    pil_img = pil_img.convert('RGB')
                    pil_img.save(out, format='JPEG', quality=jpeg_quality)
                    img_obj.mimeType = 'image/jpeg'

                blob = out.getvalue()
                old_kb = bv.byteLength / 1024
                new_kb = len(blob) / 1024
                print(f'  Image {i}: {old_kb:.0f}KB -> {new_kb:.0f}KB ({pil_img.size[0]}x{pil_img.size[1]})')
            except Exception as e:
                print(f'  Image {i}: skip ({e})')

        bv.byteOffset = offset
        bv.byteLength = len(blob)
        new_blobs.append(blob)
        offset += len(blob)

    g.buffers[0].byteLength = offset
    g.set_binary_blob(b''.join(new_blobs))
    g.save(str(output_path))

    in_size = Path(input_path).stat().st_size / 1024
    out_size = Path(output_path).stat().st_size / 1024
    print(f'\n  {in_size:.0f}KB -> {out_size:.0f}KB ({out_size/in_size*100:.0f}%)')


if __name__ == '__main__':
    input_path = sys.argv[1]
    output_path = sys.argv[2] if len(sys.argv) > 2 else input_path.replace('.glb', '_opt.glb')
    max_size = int(sys.argv[3]) if len(sys.argv) > 3 else 512
    print(f'Optimizing {input_path} -> {output_path} (max texture: {max_size}px)')
    optimize_glb(input_path, output_path, max_size)
