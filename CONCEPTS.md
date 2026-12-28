# Concepts

Shared domain vocabulary for this project — entities, named processes, and status concepts with project-specific meaning. Seeded with core domain vocabulary, then accretes as ce-compound and ce-compound-refresh process learnings; direct edits are fine. Glossary only, not a spec or catch-all.

## Ribbon arm: holding and spinning the stick

### Stick
The rod the arm swings or spins; the ribbon hangs from its far end.
*Avoid:* wand, rod (when the part on the arm is meant)

### Stick holder
A printed part that takes the place of the arm's moving jaw and holds the stick, so the gripper servo swings it.

### Spinner hub
A printed part on the gripper servo's horn that holds the stick at a fixed angle while that servo turns without stopping, so the stick's tip draws a circle.

A hub has one cone angle. Changing the angle means changing the hub.

### Cone angle
The angle between the stick and the axis a spinner hub turns about. A larger angle puts the tip further from the axis, so it moves faster at the same turning speed and sweeps a bigger circle.

### Collet
The slit sleeve that steps a holder's bore down to one stick size and grips the stick from all sides when the holder squeezes it. Every stick holder and spinner hub takes the same collet; there is one for each stick size.
*Avoid:* sleeve, pointed collet (a second design, retired)

### Collet seat
The bore in a holder or hub that a collet clicks into. All seats share one set of dimensions, measured from the mouth, so any collet and any drilled stick fit any holder.

### Shear pin
A piece of printer filament through the holder, the collet and the stick. It keeps the stick in, and it breaks in a crash before the servo takes the blow.

## Printed parts: checks

### Island
A patch of a printed layer that rests on nothing in the layer below, so it would start in mid-air. A part with an island needs supports or a change of shape.

### Keepout
A volume cut away from a turning part so that it clears a neighbour over its whole turn.

## Flagged ambiguities

- "Collet" and "sleeve" had been used for the same part, and "collet" also for a second, pointed design. There is one collet: the slit sleeve.
