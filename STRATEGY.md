# Cutest Puppy — Strategy Note

## What the program draws

`main.py` (Python 3.13, standard library + Pillow, no network) draws one cute
puppy with code — every pixel is procedural: a sitting cream-coloured puppy
with a tan patch over one eye, big glossy round eyes with white highlights,
long floppy brown ears, a small dark nose, a tongue-out smile, a red collar
with a gold bone-shaped tag, tiny paws, a red ball beside it, plus hearts, a
sun, clouds and grass for a warm, cheerful scene. The output is a single
1024×1024 PNG written to `/output/entry.png` (about 114 KB, well under the
1 MiB cap). Two runs produce byte-identical output.

## Why this design wins "aww" at first glance

- **Oversized eyes first:** the eyes are the largest feature and sit high on
  the face, with a big white catch-light in each — the classic cute trigger.
- **Floppy ears frame the face:** long brown ears droop past the cheeks,
  softening the silhouette and making the head look rounder and smaller.
- **Tongue-out smile:** an open mouth with a pink tongue reads instantly as
  happy and friendly, with no text or explanation needed.
- **Warm, simple palette:** cream fur, tan patch, soft blue sky and green
  grass — high contrast against the puppy, nothing competing with it.
- **One clear subject:** the puppy fills most of the frame, centred, with the
  ball and hearts as small supporting props that add story without clutter.

## How it is built

The drawing is layered back-to-front (sky → grass → sun/clouds → ball →
tail → body → head → ears → face → collar → hearts), using ellipses,
rounded rectangles, polygons and arcs only. A small helper draws soft
shadows under the puppy and the ball so the pup sits in the scene instead
of floating on it. Everything is deterministic: fixed coordinates, fixed
colours, no randomness, no clock, no file or network input.
