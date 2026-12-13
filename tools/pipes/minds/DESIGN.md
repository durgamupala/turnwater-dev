# Build-design format (minds pipeline, shared with the open invention engine)

The invention engine writes this at world.json `open.places[].works[].build` (engine dimension names; `from_engine.py`
converts them) or a designer writes it directly (`designs/`). Units: metres, kilograms, newtons. z up, ground at z = 0.

```
{ id, era, place, name, for, gaps_closed: {need: 0..1}, type: "invention", mount: "ground" | "wall" | "hang", hangs_from?: {part, at, fastener: {material, d_m, count}} (wall/hang: the hook, peg or nail it hangs on; checked like a pin, COM under it when hung, two fixings on a wall),
  parts: [ { id, material,                       # stuff id from the engines (open_invention.json / matter.json)
             shape: { kind, ...dims },           # see shapes.py: box x y z | cylinder r h | tube r_out r_in h | sphere r |
                                                 # cone r1 r2 h | lens r t R1 R2 | gear r h teeth | rod_path points r |
                                                 # coil r_coil r_wire pitch turns layers
             at: [x, y, z], rot: [deg x, y, z],  # centre and XYZ Euler turn
             role?, loose?, line?, earth?, length_m?, ohm?, switch?, twisted?, efficiency?, finish?: polished } ],
  joints: [ { id, kind, a, b, at: [x,y,z], axis?: [x,y,z],
              # kind: pin | bolt | rivet | peg | hinge | lash (need fastener) ; glue | solder | weld | press | thread |
              #       wedge | mortar | fused | rests_in (bonds/contacts)
              fastener: { material, d_m, l_m, count?, wraps?, through?: [part ids it is drilled through] },
              load_N? } ],
  nets: [ { id, kind: electric | light | sound | mechanical | sight | span | flash | radio, path: [part ids in order],
            cells?: [{anode, cathode, electrolyte}], drives?: {coil, core, armature},
            return?: wire | earth, detect_A?, image_on?, source_at_infinity?, observer_h_m?, stands_on_m?,
            span: {mast, wires: [...], span_m, sag_m, guys: [...], toward: +x | -x} (a line strung to the next mast),
            flash: {mirror (polished metal, must turn: in moves), stands_on_m?, observer_h_m?} (sun-flash signal)
            radio: {supply (electric net id, listed before), arms [2 metal rods], gap [2 metal balls], primary, secondary (coils),
                    core (iron rod), hammer_spring (iron strip, in moves), hammer [parts on its tip],
                    tank {coil, plates [2]}, detector {crystal (rectifies), whisker (in moves), wires [[a, b]]},
                    phone {coil, diaphragm (iron), wires [[a, b]]}, stands_on_m?, far_mast_m?} (spark radio station) } ],
  logic?: { inputs: [...], outputs: [...], elements: [{id, gate, inputs, part}], truth: {output: [rows in binary order]} },
  moves: [ { part, kind: rotate | slide, axis, range } ],
  uses: [ { use, part? | at? } ],
  claims: { "<net id>.emf_V", "<net id>.current_A", "<net id>.reach_km", "<net id>.ratio", "<lens id>.focal_m",
            "<net id>.image_m", "<net id>.pull_N", "<net id>.tension_N", mass_kg, fire_C, holds_L, float_kg, cord_N ... },
  theory: path to the theory page }
```

Every claim is recomputed by `physics_gate.py`; a claim it cannot compute fails as "unbacked".

## messenger net (12 Dec)
`{kind: messenger, loft, entrance: [low board, high board], ledge, trap?, bird: {mass_kg, span_m, fat_frac}}`. Bird flight is computed from Pennycuick's model (Modelling the Flying Bird, 2008). The span must be within 0.6-1.6 x 1.17 m^0.39 (Rayner 1988), fat at most 0.15, and the entrance at least 1.3 x the body width, with a ledge. Claims: messenger.speed_kmh and messenger.reach_km.

## wind
## ground net (12 Dec)
`{kind: ground, path (cells .. key .. buzzer coil .. lead (line, length_m = plate spacing) .. earth plate), cells, buzzer: moving armature, phone: {coil, magnet, diaphragm, case, wires}}`, soil from `site.soil_S_m` (default 0.01, 5e-4..0.5). Signalling through the soil: plate-to-earth 1/(4 sigma b); I = emf / (cells + wire + 2 plates); a twin station at r sees V = I s^2 / (pi sigma r^3) and must deliver 1 nW (x0.5 buzz duty) into its earphone (matched against its plates). Reach must be at least 1.5x the plate spacing. Claims: <id>.reach_km, <id>.current_A.

## crystal net (12 Dec)
`{kind: crystal, nodes: {name: [conductor parts]}, plus, minus, cells: [...], keys: [{input, lever, node, pivot, up, down, stud_up, stud_down}], resistors: [{part, a, b}], diodes: [{crystal, whisker, anode, cathode}], output: {coil, core, armature, node, to, lever}, truth: [...]}`. A board of one-way crystal contacts (diode-resistor logic). The truth table is SOLVED: for every input row the engines' circuit solver (Newton on Shockley diodes plus reverse leakage, from the crystal stuff's `diode` data in extra.json) gives the relay coil current, and the pull on the armature must lift it (1) or stay under half of what lifts it (0). Each node must be one touching or joined conductor, and no two nodes may touch (short). Resistors are wound wire (R from the built wire, not copper). Contact current must stay under the stuff's burn-out limit. Keys must move and their swing must land on a plus stud and a minus stud. Claims: <id>.rows, <id>.emf_V, <id>.on_mA, <id>.off_mA.

A design with a span, radio, sight or messenger net, or with `site.left_out`, must stand a `site.wind_ms` (default 25 m/s) gale: it must not overturn about its downwind footprint edge or slide, both at x1.5.

## knock net (12 Dec)
`{kind: knock, head: upright log, anvil: stone on the rock, arm: swinging beam (a rotate move with 'about'), pivot, moving: [beam, head, ...], lift_deg, pull_at: point on the beam, haulers, bowl: listening bowl}`, rock from `site.rock` (default granite; needs E, density, poisson) and `site.rock_Q` (default 40, 10..300). Signalling through bare rock: head speed from the moving parts' fall (point masses + their own bounding-box inertia); end-on rod impact, force rho c A v for 2 L / c, stress under each part's strength; anvil on the rock as Lysmer's disc on a half-space (spring 4 G a / (1 - nu), dashpot 3.4 a^2 sqrt(G rho) / (1 - nu)), integrated: dashpot energy = waves, anvil velocity spectrum centroid = frequency; 67 % as a surface wave (Miller & Pursey 1955) over a ring r x lambda x lambda with rock damping pi f r / (Q v_R); the bowl hears rho_air c omega A against ISO 226 threshold + 10 dB. Pull to lift <= haulers x 250 N. Parts fixed to the beam must be joined to it (touching is not fixed). Reach >= 100 m. Claims: <id>.reach_km, <id>.freq_Hz, <id>.wave_J, <id>.head_m_s.
